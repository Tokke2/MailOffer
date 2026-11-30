"""Verified daily archives, then compact active logs to today's records.

Windows obtains exclusive write access after closing our locked log handlers.
Busy external writers are skipped and retried, never truncated underneath them.
"""
from collections import defaultdict
from contextlib import contextmanager
from datetime import date, datetime, timedelta
import hashlib
import logging
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

RETENTION_DAYS = 7
#: Största loggfil som läses in i minnet för arkivering. Större filer
#: hoppas över (och rapporteras) i stället för att riskera MemoryError på
#: maskiner med litet ledigt RAM.
MAX_ARCHIVE_READ_BYTES = 16 * 1024 * 1024
_ARCHIVE_NAME = re.compile(
    r'.+\.log(?:\.\d+)?(?:-[0-9a-f]{16})?\.(?:zip|gz)|.+\.log(?:\.\d+)?',
    re.IGNORECASE,
)
_FLAT_DATED_ARCHIVE_RE = re.compile(
    r'(?:^|[^0-9])(\d{4}-\d{2}-\d{2})(?:[^0-9]|$).*\.log.*\.(?:zip|gz)$'
    r'|^.+\.log.*(?:^|[^0-9])(\d{4}-\d{2}-\d{2})(?:[^0-9]|$)\.(?:zip|gz)$',
    re.IGNORECASE,
)
_reported_skips = set()
_DATE_ISO = re.compile(r'^(?:=== Collected )?\[?(\d{4}-\d{2}-\d{2})(?:[ T\]|]|$)')
_DATE_EU = re.compile(r'^\[?(\d{2})/(\d{2})/(\d{4})(?:[ T\]|]|$)')


def _parse_record_date(line):
    match = _DATE_ISO.match(line)
    if match:
        try:
            return date.fromisoformat(match[1])
        except ValueError:
            pass
    match_eu = _DATE_EU.match(line)
    if match_eu:
        try:
            return date(int(match_eu[3]), int(match_eu[2]), int(match_eu[1]))
        except ValueError:
            pass
    return None


def filter_today_log_text(text, today=None, *, default_date=None):
    """Return only log lines from *today* (or later), hiding older days' entries."""
    if not text:
        return ""
    today = today or date.today()
    current = default_date or today
    kept = []
    for line in text.splitlines(keepends=True):
        parsed = _parse_record_date(line)
        if parsed is not None:
            current = parsed
        if current >= today:
            kept.append(line)
    return "".join(kept)


def snapshot(directory, name, day, data):
    folder = Path(directory) / 'archive' / day.isoformat()
    if folder.parent.is_symlink() or folder.is_symlink():
        raise OSError('Arkivet får inte vara en symbolisk länk')
    folder.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()[:16]
    target = folder / (name + '-' + digest + '.zip')
    if target.exists():
        with zipfile.ZipFile(target) as archive:
            if archive.read(name) != data:
                raise ValueError('Arkivkontrollen misslyckades: ' + str(target))
        return None
    fd, temporary = tempfile.mkstemp(prefix='.archive-', suffix='.tmp', dir=folder)
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(name, data)
        with zipfile.ZipFile(temporary) as archive:
            if archive.read(name) != data:
                raise ValueError('Arkivet kunde inte verifieras')
        os.replace(temporary, target)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return target


@contextmanager
def _exclusive(source):
    handlers = []
    # FileHandler locks pause emit() and QueueListener writes during compaction.
    for ref in list(logging._handlerList):
        handler = ref()
        if isinstance(handler, logging.FileHandler) and Path(handler.baseFilename).resolve() == source.resolve():
            handlers.append(handler)
    handlers.sort(key=id)
    held = []
    stream = None
    try:
        for handler in handlers:
            handler.acquire()
            held.append(handler)
            if hasattr(handler, 'pause_fault'):
                handler.pause_fault()
            if handler.stream is not None:
                handler.flush()
                handler.stream.close()
                handler.stream = None
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes
            import msvcrt
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
            kernel.CreateFileW.restype = wintypes.HANDLE
            handle = kernel.CreateFileW(str(source), 0xC0000000, 1, None, 3, 0x80, None)
            if handle == ctypes.c_void_p(-1).value:
                code = ctypes.get_last_error()
                if code in (5, 32, 33):
                    yield None  # an external writer/reader is using the file
                    return
                raise ctypes.WinError(code)
            try:
                fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
            except Exception:
                kernel.CloseHandle.argtypes = [wintypes.HANDLE]
                kernel.CloseHandle(handle)
                raise
            stream = os.fdopen(fd, 'r+b')
        else:
            import fcntl
            try:
                stream = source.open('r+b')
            except PermissionError:
                yield None
                return
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                yield None
                return
        yield stream
    finally:
        if stream is not None:
            stream.close()
        for handler in reversed(held):
            # Lazy reopening on emit avoids keeping unnecessary handles alive.
            try:
                if hasattr(handler, 'resume_fault'):
                    handler.resume_fault()
            finally:
                handler.release()


def archive_logs(directory, today=None, *, eligible=None, prepared=None, rewritten=None):
    directory = Path(directory)
    today = today or date.today()
    root = directory / 'archive'
    if root.is_symlink():
        raise OSError('Loggarkivet får inte vara en symbolisk länk')
    archived = []
    skipped = set()
    for source in sorted(directory.glob('*.log*')):
        if source.name in ('errors.log', 'unresolved-errors.log', 'resolved-errors.log'):
            continue  # open errors never expire
        if not re.fullmatch(r'.+\.log(?:\.\d+)?', source.name) or source.is_symlink() or not source.is_file():
            continue
        if source.name == f'native-crash-{os.getpid()}.log':
            continue  # faulthandler owns this live descriptor
        if source.stat().st_size > MAX_ARCHIVE_READ_BYTES:
            skipped.add((source.name, f'filen är större än {MAX_ARCHIVE_READ_BYTES // (1024 * 1024)} MB'))
            continue
        with _exclusive(source) as stream:
            if stream is None:
                skipped.add((source.name, 'filen används eller saknar skrivbehörighet; nytt försök senare'))
                continue
            try:
                raw = stream.read(MAX_ARCHIVE_READ_BYTES + 1)
            except MemoryError:
                # Minnepress: lämna filen orörd hellre än att krascha arkiveringen.
                skipped.add((source.name, 'minnet räckte inte just nu; nytt försök senare'))
                continue
            if len(raw) > MAX_ARCHIVE_READ_BYTES:
                skipped.add((source.name, f'filen är större än {MAX_ARCHIVE_READ_BYTES // (1024 * 1024)} MB'))
                continue
            if eligible is not None and not eligible(source, raw):
                continue  # collector must persist all errors before removing source records
            encoding = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
            try:
                text = raw.decode(encoding, errors='strict')
            except UnicodeDecodeError:
                skipped.add((source.name, 'okänd/skadad textkodning; originalet lämnas orört'))
                continue  # never rewrite undecodable bytes or a partial UTF sequence
            current = datetime.fromtimestamp(source.stat().st_mtime).date()
            groups, kept = defaultdict(list), []
            for line in text.splitlines(keepends=True):
                parsed_day = _parse_record_date(line)
                if parsed_day is not None:
                    current = parsed_day
                if current < today:
                    groups[current].append(line)
                else:
                    kept.append(line)  # keep future-dated records too; never silently lose them
            if not groups:
                continue
            for day, lines in groups.items():
                path = snapshot(directory, source.name, day, ''.join(lines).encode('utf-8'))
                if path:
                    archived.append(path)
            content = ''.join(kept)
            if encoding == 'utf-16':
                endian = 'utf-16-le' if raw.startswith(b'\xff\xfe') else 'utf-16-be'
                remaining = raw[:2] + content.encode(endian)
            else:
                remaining = (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + content.encode('utf-8')
            # Stage and fsync the complete retained text before replacing the name.
            # A crash can leave the old OR the new file, not a half-truncated log.
            fd, staged = tempfile.mkstemp(prefix='.daily-log-', suffix='.tmp', dir=directory)
            try:
                with os.fdopen(fd, 'wb') as output:
                    output.write(remaining)
                    output.flush()
                    os.fsync(output.fileno())
                shutil.copystat(source, staged)
                if prepared is not None:
                    prepared(source, Path(staged), remaining)
                stream.close()
                # Windows refuses replacement if an external app writer opened the
                # file meanwhile. Leave the original intact and retry later.
                try:
                    os.replace(staged, source)
                except PermissionError:
                    skipped.add((source.name, 'filen används eller saknar skrivbehörighet; nytt försök senare'))
                    continue
            finally:
                Path(staged).unlink(missing_ok=True)
            if rewritten is not None:
                rewritten(source, remaining)
    _prune_archives(root, today - timedelta(days=RETENTION_DAYS))
    global _reported_skips
    for name, reason in sorted(skipped - _reported_skips):
        report = logging.getLogger(__name__).info if "filen används" in reason else logging.getLogger(__name__).warning
        report("Arkivering uppskjuten för %s: %s", name, reason)
    _reported_skips = skipped
    return [path for path in archived if path.exists()]


def _prune_archives(root, cutoff) -> int:
    if not root.exists() or root.is_symlink():
        return 0
    removed = 0
    for entry in list(root.iterdir()):
        if entry.is_symlink():
            continue
        if entry.is_file():
            m = _FLAT_DATED_ARCHIVE_RE.search(entry.name)
            iso_str = (m.group(1) or m.group(2)) if m else None
            if iso_str:
                try:
                    file_day = date.fromisoformat(iso_str)
                except ValueError:
                    continue
                if file_day < cutoff:
                    try:
                        entry.unlink()
                        removed += 1
                    except OSError:
                        pass
            continue
        if not entry.is_dir():
            continue
        try:
            day = date.fromisoformat(entry.name)
        except ValueError:
            continue
        if entry.name != day.isoformat() or day >= cutoff:
            continue
        for path in list(entry.iterdir()):
            if (
                (_ARCHIVE_NAME.fullmatch(path.name) or path.name.startswith('.archive-'))
                and not path.is_symlink()
                and path.is_file()
            ):
                try:
                    path.unlink()
                    removed += 1
                except OSError:
                    pass
        try:
            if not any(entry.iterdir()):
                entry.rmdir()
        except OSError:
            pass
    return removed


def prune_archived_logs(directory, today=None, *, retention_days: int = RETENTION_DAYS) -> int:
    """Rensa arkiverade loggar äldre än ``retention_days`` (standard: 7 dagar)."""
    path = Path(directory)
    root = path if path.name == 'archive' else (path / 'archive')
    today_date = today or date.today()
    days = max(1, int(retention_days))
    return _prune_archives(root, today_date - timedelta(days=days))
