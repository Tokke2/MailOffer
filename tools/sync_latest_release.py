#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synkronisera GitHub Release-tagg + markera releasen som Latest vid kodförändring.

HÅRD REGEL i E-postofferten:
  Appens inbyggda uppdaterare (`core/github_update.py`) hämtar alltid
  `/releases/latest` över HTTPS och jämför `BUILD_ID` samt varenda appfils
  SHA-256 mot den taggade releasens commit/zipball.
  Därför MÅSTE varje verifierad kodförändring på arbetsbranchen:
    1. Flytta release-taggen (`v{__version__}`, t.ex. `v1.0.0`) till aktuell commit-SHA.
    2. Uppdatera (eller skapa) motsvarande GitHub Release med aktuell `<!-- build: ... -->`,
       `draft=False`, `prerelease=False` och `make_latest="true"`.
    3. Aldrig publicera från `main` eller `master`.

Körs automatiskt i GitHub Actions (`sync-latest-release` efter gröna tester)
och kan även köras manuellt lokalt (`python tools/sync_latest_release.py`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.release_manifest import build_manifest, release_stats
from core.release_verify import verify_release_ready
from core.version import APP_NAME, BUILD_ID, __version__

DEFAULT_REPO = "Tokke2/MailOffer"
FORBIDDEN_BRANCHES = frozenset({"main", "master", "head"})

ApiCaller = Callable[[str, str, Optional[Dict[str, Any]]], Any]


def update_release_body_build_marker(
    existing_body: str, build_id: str, note: str = ""
) -> str:
    """Uppdatera `<!-- build: ... -->` och lägg vid behov till nytt BUILD-avsnitt."""
    bid = str(build_id or "").strip()
    body = str(existing_body or "")
    marker = f"<!-- build: {bid} -->"
    if re.search(r"<!--\s*build:\s*[^>]+-->", body, flags=re.IGNORECASE):
        body = re.sub(
            r"<!--\s*build:\s*[^>]+-->",
            marker,
            body,
            count=1,
            flags=re.IGNORECASE,
        )
    else:
        body = f"{marker}\n\n{body}".strip()

    clean_note = str(note or "").strip()
    heading = f"## BUILD{bid}"
    if clean_note and heading not in body:
        body = f"{body.rstrip()}\n\n{heading}\n{clean_note}\n"
    return body


def build_release_patch_payload(
    *,
    tag: str,
    target_commitish: str,
    name: str,
    body: str,
) -> Dict[str, Any]:
    """Bygg payload som garanterar skarp release markerad som `Latest`."""
    branch_check = str(target_commitish or "").strip().lower()
    if branch_check in FORBIDDEN_BRANCHES:
        raise ValueError(
            f"Otillåten branch för release: {target_commitish!r} (main/master är förbjudna)."
        )
    return {
        "tag_name": tag,
        "target_commitish": target_commitish,
        "name": name,
        "body": body,
        "draft": False,
        "prerelease": False,
        "make_latest": "true",
    }


def clean_release_body(body: str, *, build_id: str, keep_history: int = 5) -> str:
    """Rensa release-noten: bort med dubbletter, daterade fil-listningar och skräp.

    Noten ska vara kort och sann: aktuell build överst, sedan funktioner,
    kom igång och högst `keep_history` senaste byggavsnitt. Äldre
    "Uppdaterade filer – <datum>"-block och upprepade meningar tas bort.
    """
    text = str(body or "")
    # Ta bort build-markören (sätts om sist).
    text = re.sub(r"<!--\s*build:\s*[^>]*-->", "", text, flags=re.IGNORECASE)
    # Ta bort daterade fil-listningar ("## Uppdaterade filer – <datum>") och
    # allt som hör till dem, ända fram till nästa rubrik. Radbaserat, så att
    # resten av noten (funktioner, bygghistorik) aldrig kan slukas.
    kept: list[str] = []
    skipping = False
    for line in text.splitlines():
        if re.match(r"^#{1,3}\s", line):
            skipping = bool(
                re.match(
                    r"^#{1,3}\s*Uppdaterade filer\b|^#{1,3}\s*\d{1,2}\s+\w+\s+\d{4}\b",
                    line,
                    flags=re.IGNORECASE,
                )
            )
            if skipping:
                continue
        if not skipping:
            kept.append(line)
    text = "\n".join(kept)
    # Ta bort gamla "Nytt i bygg NNNN"-rader (de hör till historiken, inte noten).
    text = re.sub(r"^\*\*Nytt i bygg \d+.*?\*\*\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\*\*Aktuellt bygg \d+.*?\*\*\s*$", "", text, flags=re.MULTILINE)
    # Behåll bara de N senaste "## BUILD..."-avsnitten. (Byggavsnitten ligger
    # ofta FÖRE funktionslistan i den gamla noten, så de plockas ut var de än
    # står och läggs sist – annars tappas historiken vid nästa körning.)
    parts = re.split(r"^(?=##\s*BUILD\d+)", text, flags=re.MULTILINE)
    head: list[str] = []
    builds: list[str] = []
    for part in parts:
        stripped = part.lstrip()
        if re.match(r"^##\s*BUILD\d+", stripped):
            builds.append(stripped if stripped.endswith("\n") else stripped + "\n")
        else:
            head.append(part)
    body_out = "".join(head)
    if builds and keep_history > 0:
        body_out = body_out.rstrip() + "\n\n" + "".join(builds[-keep_history:])
    # Kollapsa 3+ tomma rader till en.
    body_out = re.sub(r"\n{3,}", "\n\n", body_out).strip()
    return body_out


def render_release_notes(
    body: str,
    *,
    build_id: str,
    version: str = __version__,
    sha: str = "",
    branch: str = "",
    note: str = "",
    keep_history: int = 5,
) -> str:
    """Bygg en ren, verifierbar release-not utan dubbletter."""
    clean = clean_release_body(body, build_id=build_id, keep_history=keep_history)
    header = (
        f"<!-- build: {build_id} -->\n\n"
        f"# 📧 {APP_NAME} {version}\n\n"
        f"**Aktuell build: `{build_id}`** · branch `{branch or 'okänd'}` · "
        f"commit `{str(sha)[:12] or 'okänd'}`\n"
    )
    stats = ""
    try:
        root_stats = release_stats(ROOT)
        stats = (
            f"\nPaketet innehåller **{root_stats['count']} filer** "
            f"({round(int(root_stats['bytes']) / 1e6, 1)} MB) och "
            f"verifieras med SHA-256 av appens egen uppdaterare.\n"
        )
    except Exception:
        pass
    block = f"## BUILD{build_id}\n"
    clean_note = str(note or "").strip()
    if clean_note:
        block += clean_note + "\n"
    else:
        block += "- Se ändringslistan nedan.\n"
    rebuilt = clean
    # Ta bort en tidigare genererad toppsektion så att upprepade körningar
    # ger exakt samma text (idempotent).
    rebuilt = re.sub(
        r"^# 📧.*?\n\s*\*\*Aktuell build:.*?\n(?:\s*Paketet innehåller.*?\n)?",
        "",
        rebuilt,
        count=1,
        flags=re.MULTILINE | re.DOTALL,
    )
    rebuilt = re.sub(r"^# 📧.*?\n", "", rebuilt, count=1, flags=re.MULTILINE)
    rebuilt = rebuilt.strip()
    # Säkerställ att byggrubriken inte dubbleras.
    if f"## BUILD{build_id}" in rebuilt:
        block = ""
    return f"{header}{stats}\n{block}{rebuilt}\n".replace("\n\n\n", "\n\n")


def _http_github_api(
    token: str, method: str, endpoint: str, payload: Optional[Dict[str, Any]] = None
) -> Any:
    url = f"https://api.github.com/{endpoint.lstrip('/')}"
    data = (
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None
        else None
    )
    req = urllib.request.Request(url=url, data=data, method=method.upper())
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "MailOffer-ReleaseSync/1.0")
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}


def _gh_cli_api(
    method: str, endpoint: str, payload: Optional[Dict[str, Any]] = None
) -> Any:
    cmd = ["gh", "api", "-X", method.upper(), endpoint.lstrip("/")]
    stdin_text: Optional[str] = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        stdin_text = json.dumps(payload, ensure_ascii=False)
    proc = subprocess.run(
        cmd,
        input=stdin_text,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"gh api {method} {endpoint} misslyckades ({proc.returncode}): {proc.stderr.strip()}"
        )
    out = proc.stdout.strip()
    return json.loads(out) if out else {}


def make_default_api_caller() -> ApiCaller:
    token = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if token:
        return lambda method, endpoint, payload=None: _http_github_api(
            token, method, endpoint, payload
        )
    return _gh_cli_api


def sync_release(
    *,
    repo: str,
    commit_sha: str,
    branch: str,
    version: str = __version__,
    build_id: str = BUILD_ID,
    note: str = "",
    keep_notes: bool = False,
    api: Optional[ApiCaller] = None,
) -> Tuple[str, int]:
    """Flytta versionstaggen till `commit_sha` och uppdatera releasen som `Latest`."""
    sha = str(commit_sha or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError(f"Ogiltig commit-SHA: {commit_sha!r}")
    clean_branch = str(branch or "").strip()
    if clean_branch.lower() in FORBIDDEN_BRANCHES:
        raise ValueError(f"Release får aldrig synkas från {clean_branch!r}")

    caller = api or make_default_api_caller()
    tag = f"v{str(version).lstrip('v')}"

    # 1. Flytta eller skapa git-taggen refs/tags/v{version} -> exakt commit_sha
    try:
        caller(
            "PATCH",
            f"repos/{repo}/git/refs/tags/{tag}",
            {"sha": sha, "force": True},
        )
    except Exception:
        caller(
            "POST",
            f"repos/{repo}/git/refs",
            {"ref": f"refs/tags/{tag}", "sha": sha},
        )

    # 2. Hitta befintlig release för taggen (eller skapa ny)
    existing: Optional[Dict[str, Any]] = None
    releases = caller("GET", f"repos/{repo}/releases?per_page=30", None)
    if isinstance(releases, list):
        for rel in releases:
            if isinstance(rel, dict) and rel.get("tag_name") == tag:
                existing = rel
                break

    release_name = (
        str(existing.get("name") or "").strip()
        if existing
        else f"{APP_NAME} {version}"
    ) or f"{APP_NAME} {version}"
    old_body = str(existing.get("body") or "") if existing else ""
    # Noten genereras från repot/git-historiken (liten, sann och idempotent).
    # Den gamla noten används bara som reserv om genereringen misslyckas.
    updated_body = old_body if keep_notes else ""
    try:
        if keep_notes:
            raise RuntimeError("behåll noten")
        from tools.build_release_notes import default_note_for, render_clean_notes

        # Utan --note: återanvänd byggens egen beskrivning från git-historiken,
        # så att CI-synken aldrig skriver "teknisk förbättring" i stället för
        # det som faktiskt ändrades.
        effective_note = str(note or "").strip() or default_note_for(build_id, sha)
        updated_body = render_clean_notes(
            build_id=build_id,
            version=version,
            sha=sha,
            branch=clean_branch,
            note=effective_note,
        )
    except Exception:
        updated_body = render_release_notes(
            old_body,
            build_id=build_id,
            version=version,
            sha=sha,
            branch=clean_branch,
            note=note,
        )
    target = clean_branch or sha
    payload = build_release_patch_payload(
        tag=tag,
        target_commitish=target,
        name=release_name,
        body=updated_body,
    )

    if existing and existing.get("id"):
        rel_id = int(existing["id"])
        updated = caller("PATCH", f"repos/{repo}/releases/{rel_id}", payload)
    else:
        updated = caller("POST", f"repos/{repo}/releases", payload)
        rel_id = int(updated["id"])

    # 3. Verifiera att /releases/latest nu pekar på denna release
    latest = caller("GET", f"repos/{repo}/releases/latest", None)
    if not isinstance(latest, dict) or latest.get("tag_name") != tag:
        raise RuntimeError(
            f"Verifiering misslyckades: /releases/latest är {latest!r}, förväntade tagg {tag!r}"
        )
    if latest.get("draft") or latest.get("prerelease"):
        raise RuntimeError("Releasen får varken vara draft eller prerelease.")
    return tag, rel_id


def _write_step_summary(text: str) -> None:
    """Skriv till GitHub Actions Step Summary om vi kör i CI.

    Jobbloggarna går inte alltid att läsa i efterhand (t.ex. via API), men
    sammanfattningen är alltid åtkomlig. Utan den här raden var ett
    misslyckat paket i praktiken osynligt.
    """
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text.rstrip() + "\n")
    except OSError:
        pass


def build_release_bundle(
    root: Path,
    *,
    build_id: str,
    version: str,
    sha: str,
    out_dir: Path,
) -> Tuple[Path, Path]:
    """Bygg release-paketet: `<app>-<build>.zip` + `RELEASE-MANIFEST.json`.

    Paketet innehåller exakt det som uppdateraren får installera – inga
    binärer, inga hemligheter och ingen användardata. Manifestet innehåller
    SHA-256 per fil så att en halv nedladdning kan upptäckas före skrivning.
    """
    import hashlib
    import zipfile

    from core.release_manifest import (
        MANIFEST_NAME,
        build_manifest,
        collect_release_files,
        write_manifest,
    )

    root = Path(root)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = build_manifest(
        root, build_id=build_id, version=version, commit_sha=sha
    )
    manifest_path = write_manifest(out_dir / MANIFEST_NAME, manifest)

    zip_path = out_dir / f"MailOffer-{build_id}.zip"
    files = collect_release_files(root)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(root).as_posix())
        archive.write(manifest_path, MANIFEST_NAME)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    sidecar = out_dir / f"MailOffer-{build_id}.zip.sha256"
    sidecar.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")
    return zip_path, manifest_path


def upload_release_assets(
    caller: ApiCaller,
    repo: str,
    release_id: int,
    paths: list[Path],
    *,
    token: str = "",
    prune_stale_zips: bool = True,
) -> list[str]:
    """Ladda upp (eller ersätt) release-tillgångar. Returnerar namnen.

    Gamla paket från tidigare byggen tas bort samtidigt, så release-sidan
    alltid innehåller exakt ett aktuellt zip-paket + dess manifest.
    """
    uploaded: list[str] = []
    existing_assets = caller("GET", f"repos/{repo}/releases/{release_id}/assets?per_page=100", None)
    assets = [a for a in (existing_assets or []) if isinstance(a, dict)]
    by_name = {
        str(asset.get("name")): int(asset.get("id"))
        for asset in assets
        if asset.get("name") and asset.get("id")
    }

    # Manifestet laddas upp SIST, så att det alltid beskriver det zip-paket
    # som ligger bredvid det (aldrig ett halvuppladdat paket).
    ordered = sorted(
        (Path(p) for p in paths),
        key=lambda p: (p.name.lower() == "release-manifest.json", p.name),
    )

    # Ladda upp först, ersätt sedan. Ett nätavbrott mitt i får ALDRIG lämna
    # release-sidan utan paket: tidigare raderades det gamla zip-paketet innan
    # det nya fanns på plats, och då releasen sattes till Latest stod
    # användarna utan nedladdningsbart paket (appen kunde inte uppdatera).
    staged: list[tuple[str, int]] = []
    for path in ordered:
        if not path.is_file():
            continue
        if token:
            new_id = _upload_asset_http(token, repo, release_id, path)
        else:
            new_id = _upload_asset_gh(repo, release_id, path)
        staged.append((path.name, new_id))
        uploaded.append(path.name)

    # Alla id:n som hör till de filer vi just hanterade är "färska". Ett id
    # på 0 betyder att filen redan låg uppe (422 already_exists) – då är det
    # BEFINTLIGA id:t det giltiga, och det får aldrig raderas. Missades det
    # här försvann manifestet och releasen stod utan checksummor.
    handled_ids = {by_name[name] for name, _ in staged if name in by_name}
    handled_ids |= {new_id for _, new_id in staged if new_id}

    # Först när allt ligger uppe tas de gamla filerna bort.
    for name, new_id in staged:
        old_id = by_name.get(name)
        if old_id and new_id and old_id != new_id:
            try:
                caller("DELETE", f"repos/{repo}/releases/assets/{old_id}", None)
            except Exception:
                pass
    if prune_stale_zips:
        keep = {Path(path).name for path in paths}
        for asset in assets:
            name = str(asset.get("name") or "")
            asset_id = asset.get("id")
            if not name.lower().endswith(".zip") or name in keep or not asset_id:
                continue
            if int(asset_id) in handled_ids:
                continue
            try:
                caller("DELETE", f"repos/{repo}/releases/assets/{int(asset_id)}", None)
            except Exception:
                pass
    return uploaded


def _upload_asset_http(token: str, repo: str, release_id: int, path: Path) -> int:
    """Ladda upp en tillgång och returnera dess id (0 om svaret saknar id)."""
    import urllib.parse

    name = urllib.parse.quote(path.name, safe="")
    url = f"https://uploads.github.com/repos/{repo}/releases/{release_id}/assets?name={name}"
    data = Path(path).read_bytes()
    req = urllib.request.Request(url=url, data=data, method="POST")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/octet-stream")
    req.add_header("User-Agent", "MailOffer-ReleaseSync/1.0")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        if exc.code != 422 or "already_exists" not in body:
            raise RuntimeError(f"{name}: HTTP {exc.code} – {body[:300]}") from exc
        # 422 "already_exists": exakt den här filen ligger redan uppe från en
        # tidigare körning av samma build. Det är ett lyckat läge, inte ett
        # fel – filnamnet innehåller BUILD_ID, så samma namn betyder samma
        # innehåll. Returnera 0 och låt anroparen hoppa över filen.
        return 0
    try:
        return int(json.loads(raw.decode("utf-8")).get("id") or 0)
    except Exception:
        return 0


def _upload_asset_gh(repo: str, release_id: int, path: Path) -> int:
    """Ladda upp via gh och returnera tillgångens id."""
    proc = subprocess.run(
        [
            "gh",
            "api",
            "-X",
            "POST",
            f"repos/{repo}/releases/{release_id}/assets?name={Path(path).name}",
            "--input",
            str(path),
            "-H",
            "Content-Type: application/octet-stream",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Uppladdning av {Path(path).name} misslyckades: {proc.stderr.strip()[:300]}"
        )
    try:
        return int(json.loads(proc.stdout or "{}").get("id") or 0)
    except Exception:
        return 0


def _detect_git_head_and_branch() -> Tuple[str, str]:
    sha = (os.environ.get("GITHUB_SHA") or "").strip()
    if not sha:
        sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True
        ).strip()
    branch = (os.environ.get("GITHUB_REF_NAME") or "").strip()
    if not branch:
        branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(ROOT), text=True
        ).strip()
    return sha, branch


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO))
    parser.add_argument("--sha", default="")
    parser.add_argument("--branch", default="")
    parser.add_argument("--note", default="")
    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Hoppa över kvalitetsgrindarna (används bara vid felsökning).",
    )
    parser.add_argument(
        "--no-assets",
        action="store_true",
        help="Publicera utan zip/manifest (bara tagg + notes).",
    )
    parser.add_argument(
        "--keep-notes",
        action="store_true",
        help="Behåll release-noten som den är (flytta bara taggen + assets).",
    )
    args = parser.parse_args(argv)

    det_sha, det_branch = _detect_git_head_and_branch()
    sha = args.sha or det_sha
    branch = args.branch or det_branch

    # 1. Grindar: en trasig release får aldrig publiceras.
    if not args.skip_checks:
        check = verify_release_ready(
            ROOT, expected_build_id=BUILD_ID, note=args.note
        )
        print(check.summary())
        for warning in check.warnings:
            print(f"VARNING: {warning}")
        if not check.ok:
            for error in check.errors:
                print(f"FEL: {error}")
            return 2

    # 2. Tagg + release-notes (rensade, utan dubbletter).
    tag, rel_id = sync_release(
        repo=args.repo,
        commit_sha=sha,
        branch=branch,
        note=args.note,
        keep_notes=args.keep_notes,
    )

    # 3. Paket + manifest som release-tillgångar, så även uppdateraren kan
    #    ladda ner exakt samma filer som granskades här.
    uploaded: list[str] = []
    upload_failed = False
    if not args.no_assets:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="mailoffer-release-") as tmp:
            zip_path, manifest_path = build_release_bundle(
                ROOT,
                build_id=BUILD_ID,
                version=__version__,
                sha=sha,
                out_dir=Path(tmp),
            )
            token = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
            # Uppladdningen MÅSTE få kasta vidare: ett tyst undantag här gjorde
            # att städningen av gamla zip-paket aldrig kördes, att releasen
            # kunde stå tom, och att kommandot ändå rapporterade exit 0.
            try:
                uploaded = upload_release_assets(
                    make_default_api_caller(),
                    args.repo,
                    rel_id,
                    [zip_path, manifest_path],
                    token=token,
                )
            except Exception as exc:
                import traceback

                upload_failed = True
                print(f"FEL: kunde inte ladda upp release-paketet: {exc}")
                traceback.print_exc()
                _write_step_summary(
                    "### Release-paketet kunde inte laddas upp\n\n"
                    f"`{type(exc).__name__}: {exc}`\n\n"
                    "```\n" + traceback.format_exc()[-3000:] + "\n```\n"
                )

    print(
        f"Synkade GitHub Release {tag} (id={rel_id}, make_latest=true) -> {sha[:12]} ({branch}), "
        f"BUILD_ID={BUILD_ID}, assets={uploaded or 'inga'}"
    )
    if upload_failed:
        print("AVBRUTET: release-paketet ligger inte uppe – kör om eller använd 'Reparera release-paket'.")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
