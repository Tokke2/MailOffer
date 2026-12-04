"""Incremental, local-only collection of errors from the app's log files."""
from __future__ import annotations

import atexit
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading

NAME = 'errors.log'
MAX_SIZE = 5 * 1024 * 1024
# Läses högst per källa och pass. Sänkt från 1 MB: på maskiner med litet
# ledigt RAM kan en enda stor läsning ge MemoryError som dödar hela
# insamlingen. 256 kB räcker gott för tusentals loggrader per pass.
MAX_READ = 256 * 1024
_HEADER = re.compile(r'^(?:\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d|[^|\n]{8,40}\s\|)')
_RAW_HEADER = re.compile(r'^\[?(?:ERROR|CRITICAL|FATAL|WARNING|INFO|DEBUG|TRACE)\b', re.I)
_LEVEL = re.compile(r'\|\s*(ERROR|CRITICAL|FATAL|WARNING)\s*\|', re.I)
_TRACE = re.compile(r'Traceback \(most recent call last\)|Fatal Python error|\b\w*(?:Error|Exception):|Unhandled .*exception', re.I)
# Rådgivande sändningskontroller (SEND_CHECK) är information om inställningar och
# nät, inte driftfel. De ska aldrig fylla den aktiva felloggen – t.ex. avsaknad
# av signatur eller ofullständig DNS är ett konfigurationsläge, inte en krasch.
_ADVISORY = re.compile(
    r'\|\s*WARNING\s*\|.*\bSEND_CHECK\b|\bSEND_CHECK\s+'
    r'(?:signature_not_configured|DNS incomplete|DNS is record discovery only|'
    r'SPF/DMARC receiver evaluation|remote_images|unresolved_placeholder|'
    r'empty_subject|empty_plain_body|missing_[a-z_]+)\b',
    re.I,
)


def redact(text):
    # Keep output readable, but never intentionally copy credential values.
    text = re.sub(r'''(?ix)((?:password|passwd|token|authorization|secret)["']?\s*[=:]\s*)(?:(?:Bearer|Basic)\s+\S+|"[^"\n]*"|'[^'\n]*'|[^\s,;]+)''', r'\1[REDACTED]', text)
    return re.sub(r'(?i)(AUTH\s+(?:PLAIN|LOGIN)\s+)\S+', r'\1[REDACTED]', text)


def is_advisory(text):
    """True för rådgivande SEND_CHECK-rader som inte är driftfel.

    De hör hemma i sändningsdiagnostiken och i ``app.log``, aldrig i den
    aktiva felloggen ``errors.log`` (användaren rensar den inte manuellt).
    """
    if not text:
        return False
    flat = re.sub(r'\s+', ' ', str(text))
    if not _ADVISORY.search(flat):
        return False
    # En riktig krasch i samma post väger alltid tyngre än rådgivningen.
    return not _TRACE.search(flat)


def is_test_fixture(text):
    """True för medvetet kastade fel i testsviten (t.ex. "filen är låst").

    Testerna simulerar låsta filer för att verifiera rollback. De raderna är
    inte driftfel och får aldrig bli en permanent post i ``errors.log`` – det
    var precis så en gammal "filen är låst"-post kunde ligga kvar i månader.
    """
    flat = re.sub(r"\s+", " ", str(text or ""))
    return (
        "/tests/" in flat.replace("\\", "/")
        or "tests\\" in flat
        or "unittest" in flat.lower() and "mock" in flat.lower()
    )


def is_error(text, source):
    if source.startswith(('native-crash-', 'startup_crash', 'low_level_crash')):
        return bool(text.strip())
    if is_advisory(text):
        return False
    if is_test_fixture(text):
        return False
    nested_info = re.search(r'\bstderr:\s*\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:[,.]\d+)?\s*\|\s*(?:INFO|DEBUG|TRACE)\s*\|', text)
    if nested_info and "diagnostics" in source.lower() and not _TRACE.search(text):
        return False  # old diagnostics versions mislabeled normal stderr logging
    if _LEVEL.search(text) or _TRACE.search(text):
        return True
    if 'launcher' in source.lower() or source == 'startup.log':
        # Successful "exit code=0; script error=0" must not become an error.
        for value in re.findall(r'(?:exit code|script error|error)\s*=\s*(-?\d+)', text, re.I):
            if int(value):
                return True
        value = re.search(r'Launch error=(.*)', text, re.I)
        return bool(value and value.group(1).strip() not in ('', '0'))
    return bool(re.search(r'(?:^\s*|\[)(?:ERROR|CRITICAL|FATAL|WARNING)\b', text, re.I))


@contextmanager
def _locked(directory):
    """OS releases this lock even if the process crashes."""
    with (directory / 'errors.lock').open('a+b') as stream:
        if os.name == 'nt':
            import msvcrt
            if stream.seek(0, 2) == 0:
                stream.write(b'0')
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


class ErrorLogCollector:
    def __init__(self, base, *, canonical_layout=False):
        self.canonical_layout = canonical_layout
        self.base = Path(base).resolve()
        self.directory = self.base / 'logs'
        self.directory.mkdir(parents=True, exist_ok=True)
        if canonical_layout:
            for name in ('app.log', 'startup.log'):
                target = self.directory / name
                if target.is_symlink():
                    raise OSError('Aktiv logg får inte vara en symbolisk länk')
                target.touch(exist_ok=True)
        self.path = self.directory / NAME
        self.state_path = self.directory / 'errors.state.json'
        self.inputs = [self.directory]
        self._stop = threading.Event()
        self._thread = None
        self._archive_day = None
        self._last_archive = 0.0
        self._last_archived_sig = None
        self._last_failure = None
        self._history_verified = False
        self._build_cleanup_verified = False
        self._state_cache = None
        self._state_sig = None
        self._mutex = threading.RLock()

    def _sources(self):
        found = set()
        for directory in self.inputs:
            if directory.is_symlink():
                continue
            for path in directory.glob('*.log*'):
                if re.fullmatch(r'.+\.log(?:\.\d+)?', path.name) and not path.name.startswith(('errors.log', 'unresolved-errors.log', 'resolved-errors.log')):
                    if path.is_file() and not path.is_symlink():
                        found.add(path)
        return sorted(found, key=lambda p: (p.stat().st_mtime, str(p)))[-128:]

    def _append(self, source, text):
        if self.path.is_symlink():
            raise OSError('Combined error log must not be a symbolic link')
        text = redact(text)
        from core.open_errors import record_error
        record_error(self.directory, source, text)

    def _load_index(self):
        try:
            st = self.state_path.stat()
            sig = (st.st_mtime_ns, st.st_size)
            if self._state_cache is not None and self._state_sig == sig:
                return dict(self._state_cache)
            state = json.loads(self.state_path.read_text(encoding='utf-8'))
            if isinstance(state, dict):
                self._state_cache = dict(state)
                self._state_sig = sig
                return dict(state)
        except (OSError, ValueError):
            pass
        self._state_cache = None
        self._state_sig = None
        return {}

    def _save_index(self, state):
        fd, temporary = tempfile.mkstemp(prefix='.errors-state-', dir=self.directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(state, stream)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.state_path)
            try:
                st = self.state_path.stat()
                self._state_cache = dict(state)
                self._state_sig = (st.st_mtime_ns, st.st_size)
            except OSError:
                self._state_cache = None
                self._state_sig = None
        finally:
            Path(temporary).unlink(missing_ok=True)

    @staticmethod
    def _source_identity(source):
        info = source.stat()
        return f'{info.st_dev}:{info.st_ino}' if info.st_ino else str(source.resolve())

    def _recover_archive_cursors(self):
        journals = sorted(self.directory.glob('.archive-cursor-*.json'))
        if not journals:
            return
        try:
            state = json.loads(self.state_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            state = {}
        if not isinstance(state, dict):
            state = {}
        for journal in journals:
            if journal.is_symlink():
                raise ValueError('Arkivjournalen får inte vara en symbolisk länk')
            row = json.loads(journal.read_text(encoding='utf-8'))
            name = row['source']
            if Path(name).name != name or not re.fullmatch(r'.+\.log(?:\.\d+)?', name):
                raise ValueError('Ogiltig arkivjournal')
            source = self.directory / name
            if source.exists() and not source.is_symlink() and self._source_identity(source) == row['identity']:
                # The staged inode became the active file. Resume after retained,
                # already-collected records even if the process died before index save.
                state[row['identity']] = row['cursor']
        self._save_index(state)
        for journal in journals:
            journal.unlink()

    def collect(self, *, final=False):
        """One bounded pass. Original logs are read only; output is never an input."""
        with self._mutex, _locked(self.directory):
            self._recover_archive_cursors()
            needs_history = (
                not self._history_verified
                or not (self.directory / 'error-issues.sqlite3').exists()
                or not self.path.exists()
                or (self.directory / 'unresolved-errors.log').exists()
                or any(
                    re.fullmatch(r'errors\.log\.\d+', p.name)
                    for p in self.directory.glob('errors.log.*')
                )
            )
            if needs_history:
                from core.open_errors import import_history
                import_history(self.directory)
                self._history_verified = True
            state = self._load_index()
            original_state = dict(state)
            count = 0
            active = {}
            for source in self._sources():
                key = None
                try:
                    info = source.stat()
                    key = f'{info.st_dev}:{info.st_ino}' if info.st_ino else str(source.resolve())
                    previous = state.get(key, {})
                    if not isinstance(previous, dict):
                        previous = {}
                    if not info.st_size:
                        continue
                    if (not isinstance(previous.get('offset', 0), int) or previous.get('offset', 0) < 0
                            or not isinstance(previous.get('prefix_length', 1), int)
                            or not 1 <= previous.get('prefix_length', 1) <= 64):
                        previous = {}
                    with source.open('rb') as stream:
                        prefix_length = int(previous.get('prefix_length', min(info.st_size, 64)))
                        prefix = hashlib.sha256(stream.read(prefix_length)).hexdigest()
                        offset = int(previous.get('offset', 0))
                        continuation = bool(previous.get('continuation', False))
                        if offset > info.st_size or prefix != previous.get('prefix', prefix):
                            offset, continuation = 0, False
                        if not final and offset == info.st_size:
                            active[key] = dict(
                                offset=offset,
                                prefix=prefix,
                                prefix_length=prefix_length,
                                continuation=continuation,
                            )
                            continue
                        stream.seek(0)
                        encoding = 'utf-16-le' if stream.read(2) == b'\xff\xfe' else 'utf-8'
                        stream.seek(offset)
                        raw = stream.read(MAX_READ)
                    newline = b'\n\x00' if encoding == 'utf-16-le' else b'\n'
                    end = raw.rfind(newline)
                    consumed = end + len(newline) if end >= 0 else 0
                    if (final and len(raw) < MAX_READ) or (not consumed and len(raw) == MAX_READ):
                        consumed = len(raw)
                        if encoding == 'utf-16-le':
                            consumed -= consumed % 2
                    # Wait for complete lines (including UTF-16 code units).
                    text = raw[:consumed].decode(encoding, errors='replace').lstrip('\ufeff')
                    blocks, block, has_header = [], [], False
                    for line in text.splitlines(keepends=True):
                        if _HEADER.match(line) or _RAW_HEADER.match(line):
                            if block:
                                blocks.append((''.join(block), has_header))
                            block, has_header = [], True
                        block.append(line)
                    if block:
                        blocks.append((''.join(block), has_header))
                    for text, headed in blocks:
                        error = is_error(text, source.name) or (continuation and not headed)
                        if error:
                            self._append(str(source), text)
                            count += 1
                        continuation = error
                    active[key] = dict(offset=offset + consumed, prefix=prefix, prefix_length=prefix_length, continuation=continuation)
                except (OSError, ValueError, MemoryError):
                    # Minnepress ska aldrig stoppa insamlingen: behåll
                    # föregående markör och försök igen nästa pass.
                    if key in state:
                        active[key] = state[key]
            # Retain cursor identities across renames/rotation; no message text is stored.
            for key, value in active.items():
                state.pop(key, None)
                state[key] = value
            state = dict(list(state.items())[-512:])
            if state != original_state or not self.state_path.exists():
                self._save_index(state)
            if not self._build_cleanup_verified:
                from core.open_errors import (
                    auto_cleanup_fixed_issues,
                    purge_advisory_issues,
                )
                auto_cleanup_fixed_issues(self.directory)
                # Rådgivande SEND_CHECK-rader (t.ex. avsaknad av signatur)
                # städas bort direkt – de är konfiguration, inte fel.
                purge_advisory_issues(self.directory)
                self._build_cleanup_verified = True
            if not self.path.exists():
                self.path.touch()
            return count

    def archive_completed_logs(self, today=None):
        """Only compact sources fully ingested into the persistent error registry."""
        from core.log_archive import archive_logs
        self.collect(final=True)
        with self._mutex, _locked(self.directory):
            state = json.loads(self.state_path.read_text(encoding='utf-8')) if self.state_path.exists() else {}
            def eligible(source, raw):
                if re.fullmatch(r"errors\.log\.\d+", source.name):
                    return True  # legacy summaries were imported before this pass
                row = state.get(self._source_identity(source), {})
                length = row.get('prefix_length', 0)
                return (row.get('offset') == len(raw) and length > 0 and
                        hashlib.sha256(raw[:length]).hexdigest() == row.get('prefix')) or not raw
            def cursor(source, remaining):
                size = min(len(remaining), 64) or 1
                old = state.get(self._source_identity(source), {})
                return dict(offset=len(remaining), prefix_length=size,
                    prefix=hashlib.sha256(remaining[:size]).hexdigest(),
                    continuation=old.get('continuation', False) if remaining else False)
            def journal_path(source):
                digest = hashlib.sha256(source.name.encode('utf-8')).hexdigest()[:16]
                return self.directory / ('.archive-cursor-' + digest + '.json')
            def prepared(source, staged, remaining):
                data = dict(source=source.name, identity=self._source_identity(staged), cursor=cursor(source, remaining))
                path = journal_path(source)
                fd, temporary = tempfile.mkstemp(prefix='.archive-cursor-', suffix='.tmp', dir=self.directory)
                try:
                    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                        json.dump(data, stream)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, path)
                finally:
                    Path(temporary).unlink(missing_ok=True)
            def rewritten(source, remaining):
                data = json.loads(journal_path(source).read_text(encoding='utf-8'))
                state[data['identity']] = data['cursor']
                self._save_index(state)
                journal_path(source).unlink()
            archived = archive_logs(self.directory, today, eligible=eligible, prepared=prepared, rewritten=rewritten)
            if self.canonical_layout:
                from core.log_archive import _exclusive, snapshot
                import logging
                legacy = set(self._sources())
                legacy.update(p for p in self.directory.glob('errors.log.*')
                              if re.fullmatch(r'errors\.log\.\d+', p.name) and p.is_file() and not p.is_symlink())
                for source in sorted(legacy):
                    if source.name in ('app.log', 'startup.log'):
                        continue
                    # Never retire files still owned by a running handler/writer.
                    if any(isinstance(ref(), logging.FileHandler) and
                           Path(ref().baseFilename).resolve() == source.resolve()
                           for ref in list(logging._handlerList) if ref() is not None):
                        continue
                    with _exclusive(source) as stream:
                        if stream is None:
                            continue
                        # Läs aldrig mer än 16 MB i taget till minnet; större
                        # filer lämnas orörda och arkiveras vid ett senare
                        # tillfälle i stället för att riskera MemoryError.
                        _MAX_LEGACY_READ = 16 * 1024 * 1024
                        try:
                            raw = stream.read(_MAX_LEGACY_READ + 1)
                        except MemoryError:
                            continue
                        if len(raw) > _MAX_LEGACY_READ or not eligible(source, raw):
                            continue
                        day = datetime.fromtimestamp(source.stat().st_mtime).date()
                        path = snapshot(self.directory, source.name, day, raw)
                        stream.close()
                        try:
                            source.unlink()
                        except PermissionError:
                            continue
                        if path:
                            archived.append(path)
                from core.log_archive import prune_archived_logs
                prune_archived_logs(self.directory, today=today)
            return [p for p in archived if p.exists()]

    def start(self):
        if self._thread is not None:
            return
        def loop():
            import time
            idle_wait = 5.0
            prev_sig = None
            while not self._stop.is_set():
                try:
                    collected = self.collect()
                    sources_sig = []
                    for src in self._sources():
                        try:
                            st = src.stat()
                            sources_sig.append((str(src), st.st_size, st.st_mtime_ns))
                        except OSError:
                            continue
                    sig_tuple = tuple(sources_sig)
                    day = datetime.now().date()
                    now_mono = time.monotonic()
                    if self._archive_day != day or (
                        now_mono - self._last_archive >= 60
                        and sig_tuple != self._last_archived_sig
                    ):
                        self.archive_completed_logs(today=day)
                        self._archive_day = day
                        self._last_archive = now_mono
                        self._last_archived_sig = sig_tuple
                    if collected > 0 or sig_tuple != prev_sig:
                        idle_wait = 5.0
                    else:
                        idle_wait = min(15.0, idle_wait + 5.0)
                    prev_sig = sig_tuple
                    self._last_failure = None
                except Exception as exc:
                    idle_wait = 5.0
                    failure = f"{type(exc).__name__}: {exc}"
                    if failure != self._last_failure:
                        import logging
                        logging.getLogger(__name__).warning("Logginsamling/arkivering misslyckades: %s", failure)
                        self._last_failure = failure
                self._stop.wait(idle_wait)
        self._thread = threading.Thread(target=loop, name='ErrorLogCollector', daemon=True)
        self._thread.start()
        atexit.register(self.stop)

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=10)
            if self._thread.is_alive():
                return  # Do not concurrently collect during shutdown.
        try:
            self.collect(final=True)
        except Exception:
            pass


if __name__ == '__main__':
    # Optional troubleshooting without importing Qt or starting the app.
    import argparse
    parser = argparse.ArgumentParser(description='Collect MailOffer log errors locally (no Qt).')
    parser.add_argument('--base-dir', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    collector = ErrorLogCollector(args.base_dir)
    collector.collect(final=True)
    print(collector.path)
