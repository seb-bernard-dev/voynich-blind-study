#!/usr/bin/env python3
"""Phase 22 Stage 2 — Turnkey Automated Publishing Engine (`publish_release_v22.py`).

Pure Python 3.13 stdlib ONLY (`argparse`, `datetime`, `json`, `os`, `pathlib`, `re`,
`shutil`, `subprocess`, `sys`, `urllib.error`, `urllib.request`).

Modes:
  --dry-run (DEFAULT — strictly local, ZERO remote pushes, ZERO repo creations, ZERO deploys!)
      1. Pre-flight integrity gate: verifies RELEASE_SHA256_V18.txt (23/23 OK),
         PUBLIC_RELEASE_SHA256_V20.txt (12/12 OK), PUBLIC_RELEASE_SHA256_V21.txt (OK),
         and runs `unittest discover` unless `--skip-tests` is passed.
      2. Builds a spotless isolated GitHub export in `publish_kit/github_export/` copying
         ONLY clean repo files and strictly excluding `2002046.pdf`, `data/scans/`,
         `*.zip`, `MANUSCRIPT_MONOGRAPH.pdf`, `MANUSCRIPT_FINAL_RELEASE_V18/`,
         `output/handoff/`, `publish_kit/`, `.DS_Store`, `__pycache__/`, `*.tmp*`,
         `scripts/.publish_state.json`, and any file >= 35 MiB.
      3. Hard safety audit on `publish_kit/github_export/` (aborts nonzero on any violation).
      4. Initializes a fresh single-commit `main` git repo inside `publish_kit/github_export/`.
      5. Rebuilds & audits `publish_kit/cloudflare_pages/` (< 25 MiB every file, 0 forbidden
         files, 0 Giscus artifacts), runs read-only `gh auth status` & `npx --version`
         checks, and prints exact Stage A / Stage B readiness summary.

  --stage-a (ONLY when explicitly invoked by the user):
      Creates public GitHub repo `seb-bernard-dev/voynich-blind-study` (idempotent), sets
      description/homepage/topics, pushes spotless `main` from `publish_kit/github_export/`,
      rebuilds & deploys Cloudflare Pages ($0 static unlimited), smoke-tests live HTTP 200
      URLs, and prints the single browser URL needed before Stage B:
      `https://zenodo.org/account/settings/github/`.

  --stage-b (ONLY when explicitly invoked after flipping Zenodo GitHub toggle ON):
      Cuts GitHub Release `v1.0.0` uploading Monograph, Offline Zip, all 4 bilingual PDFs,
      `FINAL_RESEARCH_PAPER_V18.pdf`, and `PUBLIC_RELEASE_SHA256_V21.txt`, then rebuilds
      `publish_kit/cloudflare_pages/` with `--releases-base-url` and redeploys Cloudflare Pages.

  --set-doi <DOI>:
      Strictly validates `^10\\.5281/zenodo\\.\\d+$`, stamps live Zenodo DOI via
      `build_publish_kit_v21.py --zenodo-doi <DOI>`, refreshes `publish_kit/github_export/`,
      and (unless `--dry-run`) pushes the DOI commit & redeploys Cloudflare Pages.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
BUILD_KIT_SCRIPT = REPO_ROOT / "src" / "build_publish_kit_v21.py"

EXPORT_DIR = REPO_ROOT / "publish_kit" / "github_export"
CF_DIR = REPO_ROOT / "publish_kit" / "cloudflare_pages"
STATE_FILE = REPO_ROOT / "scripts" / ".publish_state.json"

V18_SHA256 = REPO_ROOT / "RELEASE_SHA256_V18.txt"
V20_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"
V21_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V21.txt"

DEFAULT_REPO = "seb-bernard-dev/voynich-blind-study"
DEFAULT_CF_PROJECT = "voynich-blind-study"
RELEASE_TAG = "v1.0.0"

GIT_AUTHOR_NAME = "Sébastien Bernard"
GIT_AUTHOR_EMAIL = "seb-bernard-dev@users.noreply.github.com"

GITHUB_MAX_FILE_BYTES = 35 * 1024 * 1024  # 35 MiB
CF_MAX_FILE_BYTES = 25 * 1024 * 1024      # 25 MiB

ZENODO_DOI_RE = re.compile(r"^10\.5281/zenodo\.\d+$")

REPO_DESCRIPTION = (
    "Unmasking the Voynich Manuscript (Beinecke MS 408): 18-Phase Blind Computational "
    "& Forensic Investigation — Bilingual Open-Science Edition (EN / FR-CA)"
)
REPO_TOPICS: tuple[str, ...] = (
    "voynich-manuscript",
    "beinecke-ms-408",
    "computational-codicology",
    "cryptanalysis",
    "historical-forensics",
    "information-theory",
    "open-science",
    "python",
    "bilingual-en-fr",
)

ROOT_EXPLICIT_FILES: tuple[str, ...] = (
    "README.md",
    "CITATION.cff",
    ".zenodo.json",
    "LICENSE",
    ".gitignore",
    "wrangler.jsonc",
    "README_PUBLIC_EDITION_V19.md",
    "README_BILINGUAL_PUBLIC_V20.md",
    "FINDINGS.md",
    "RELEASE_SHA256_V18.txt",
)

WEB_PDF_FILES: tuple[str, ...] = (
    "VOYNICH_QUICK_STORY_EN.pdf",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
    "VOYNICH_FINAL_HUMAN_REPORT.pdf",
    "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
    "FINAL_RESEARCH_PAPER_V18.pdf",
    "MANUSCRIPT_PREPRINT_V17.pdf",
)

CLEAN_COPY_DIRS: tuple[str, ...] = (
    "src",
    "tests",
    "scripts",
    "public_edition",
    "atlas",
    "monograph",
    "data",
)

STAGE_B_RELEASE_ASSETS: tuple[str, ...] = (
    "MANUSCRIPT_MONOGRAPH.pdf",
    "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip",
    "VOYNICH_QUICK_STORY_EN.pdf",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
    "VOYNICH_FINAL_HUMAN_REPORT.pdf",
    "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
    "FINAL_RESEARCH_PAPER_V18.pdf",
    "PUBLIC_RELEASE_SHA256_V21.txt",
)

FORBIDDEN_FILENAMES: frozenset[str] = frozenset(
    {
        "2002046.pdf",
        "MANUSCRIPT_MONOGRAPH.pdf",
        ".DS_Store",
        "Thumbs.db",
        ".publish_state.json",
        "AGENT_HANDOFF.md",
        "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md",
        "PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md",
    }
)

FORBIDDEN_DIRNAMES: frozenset[str] = frozenset(
    {
        "__pycache__",
        "MANUSCRIPT_FINAL_RELEASE_V18",
        "publish_kit",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".wrangler",
        "node_modules",
    }
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _fmt_mib(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.2f} MiB"


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    _atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _load_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _run(
    cmd: list[str],
    *,
    cwd: Path = REPO_ROOT,
    check: bool = True,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=capture,
        text=True,
    )
    if check and proc.returncode != 0:
        detail = ""
        if capture:
            detail = f"\nSTDOUT:\n{proc.stdout.strip()}\nSTDERR:\n{proc.stderr.strip()}"
        raise RuntimeError(f"Command failed (exit {proc.returncode}): {' '.join(cmd)}{detail}")
    return proc


def _verify_sha256_manifest(manifest: Path, expected_min_ok: int | None = None) -> int:
    if not manifest.is_file():
        raise FileNotFoundError(f"Missing SHA-256 manifest: {manifest}")
    res = _run(["shasum", "-a", "256", "-c", str(manifest)], cwd=REPO_ROOT, check=True)
    ok_lines = [ln for ln in res.stdout.splitlines() if ln.strip().endswith(": OK")]
    if expected_min_ok is not None and len(ok_lines) != expected_min_ok:
        raise RuntimeError(
            f"{manifest.name}: expected {expected_min_ok} OK lines, got {len(ok_lines)}"
        )
    return len(ok_lines)


def _is_forbidden_rel(rel_posix: str, is_dir: bool = False) -> bool:
    parts = Path(rel_posix).parts
    if not parts:
        return False
    name = parts[-1]
    if any(p in FORBIDDEN_DIRNAMES for p in parts):
        return True
    if len(parts) >= 2 and parts[0] == "data" and parts[1] == "scans":
        return True
    if len(parts) >= 2 and parts[0] == "output" and parts[1] == "handoff":
        return True
    if is_dir:
        return False
    if name in FORBIDDEN_FILENAMES:
        return True
    if name.endswith((".zip", ".pyc", ".pyo")) or ".tmp" in name:
        return True
    return False


# ---------------------------------------------------------------------------
# Pre-Flight, Spotless Export & Auditing
# ---------------------------------------------------------------------------


def run_preflight(skip_tests: bool = False) -> dict[str, int]:
    print("[1/5] Pre-flight cryptographic & test integrity gate...")
    v18_ok = _verify_sha256_manifest(V18_SHA256, expected_min_ok=23)
    v20_ok = _verify_sha256_manifest(V20_SHA256, expected_min_ok=12)
    v21_ok = _verify_sha256_manifest(V21_SHA256)
    print(
        f"      SHA-256 OK: V18 {v18_ok}/23 · V20 {v20_ok}/12 · V21 {v21_ok}/{v21_ok}"
    )

    if not skip_tests:
        print("      Running full unittest suite (python3 -B -m unittest discover -s tests)...")
        _run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=REPO_ROOT, check=True)
        print("      Full unittest suite PASSED.")
    else:
        print("      (--skip-tests supplied: skipped unittest discover)")
    return {"v18_ok": v18_ok, "v20_ok": v20_ok, "v21_ok": v21_ok}


def _copy_clean_file(src: Path, dst: Path) -> bool:
    rel = src.relative_to(REPO_ROOT).as_posix()
    if _is_forbidden_rel(rel, is_dir=False):
        return False
    sz = src.stat().st_size
    if sz >= GITHUB_MAX_FILE_BYTES:
        raise RuntimeError(
            f"Refusing to stage file >= 35 MiB into GitHub export: {rel} ({_fmt_mib(sz)})"
        )
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def stage_spotless_github_export() -> dict[str, Any]:
    print(f"[2/5] Staging spotless isolated GitHub export -> {EXPORT_DIR.relative_to(REPO_ROOT)}/ ...")
    EXPORT_DIR.parent.mkdir(parents=True, exist_ok=True)
    if EXPORT_DIR.exists():
        shutil.rmtree(EXPORT_DIR)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    copied = 0
    seen_root: set[str] = set()

    # 1. Explicit root metadata/config files
    for fname in ROOT_EXPLICIT_FILES:
        src = REPO_ROOT / fname
        if not src.is_file():
            raise FileNotFoundError(f"Required export root file missing: {fname}")
        if _copy_clean_file(src, EXPORT_DIR / fname):
            copied += 1
            seen_root.add(fname)

    # 2. All root *.md research dossiers and PUBLIC_RELEASE_SHA256_*.txt / RELEASE_SHA256_*.txt
    for pattern in ("*.md", "PUBLIC_RELEASE_SHA256_*.txt", "RELEASE_SHA256_*.txt"):
        for src in sorted(REPO_ROOT.glob(pattern)):
            if not src.is_file() or src.name in seen_root:
                continue
            if _copy_clean_file(src, EXPORT_DIR / src.name):
                copied += 1
                seen_root.add(src.name)

    # 3. Web PDFs (< 25 MiB)
    for pdf_name in WEB_PDF_FILES:
        src = REPO_ROOT / pdf_name
        if not src.is_file():
            raise FileNotFoundError(f"Required web PDF missing: {pdf_name}")
        sz = src.stat().st_size
        if sz >= CF_MAX_FILE_BYTES:
            raise RuntimeError(f"Web PDF exceeds 25 MiB cap: {pdf_name} ({_fmt_mib(sz)})")
        if _copy_clean_file(src, EXPORT_DIR / pdf_name):
            copied += 1
            seen_root.add(pdf_name)

    # 4. Clean directory trees (src/, tests/, scripts/, public_edition/, atlas/, monograph/, data/)
    for dir_name in CLEAN_COPY_DIRS:
        src_dir = REPO_ROOT / dir_name
        if not src_dir.is_dir():
            raise FileNotFoundError(f"Required clean export directory missing: {dir_name}/")
        for root, dirs, files in os.walk(src_dir):
            root_path = Path(root)
            rel_root = root_path.relative_to(REPO_ROOT)
            # Prune forbidden directories (including data/scans/, __pycache__/, etc.)
            kept_dirs: list[str] = []
            for d in sorted(dirs):
                d_rel = (rel_root / d).as_posix()
                if not _is_forbidden_rel(d_rel, is_dir=True):
                    kept_dirs.append(d)
            dirs[:] = kept_dirs

            for fn in sorted(files):
                src_fp = root_path / fn
                rel_fp = src_fp.relative_to(REPO_ROOT)
                if _is_forbidden_rel(rel_fp.as_posix(), is_dir=False):
                    continue
                if _copy_clean_file(src_fp, EXPORT_DIR / rel_fp):
                    copied += 1

    print(f"      Copied {copied} clean files into {EXPORT_DIR.relative_to(REPO_ROOT)}/.")
    return {"copied_files": copied}


def audit_github_export() -> dict[str, Any]:
    print("[3/5] Running hard safety audit on publish_kit/github_export/ ...")
    if not EXPORT_DIR.is_dir():
        raise RuntimeError(f"GitHub export dir missing: {EXPORT_DIR}")

    violations: list[str] = []
    file_count = 0
    total_bytes = 0
    max_bytes = 0
    max_rel = ""

    for root, dirs, files in os.walk(EXPORT_DIR):
        root_path = Path(root)
        # Skip .git internal directory during post-commit checks
        if ".git" in dirs:
            dirs.remove(".git")
        for d in sorted(dirs):
            rel_d = (root_path / d).relative_to(EXPORT_DIR).as_posix()
            if _is_forbidden_rel(rel_d, is_dir=True):
                violations.append(f"FORBIDDEN DIR: {rel_d}")
        for fn in sorted(files):
            fp = root_path / fn
            rel = fp.relative_to(EXPORT_DIR).as_posix()
            sz = fp.stat().st_size
            file_count += 1
            total_bytes += sz
            if sz > max_bytes:
                max_bytes = sz
                max_rel = rel
            if _is_forbidden_rel(rel, is_dir=False):
                violations.append(f"FORBIDDEN FILE: {rel}")
            if sz >= GITHUB_MAX_FILE_BYTES:
                violations.append(
                    f"FILE >= 35 MiB: {rel} ({sz:,} B = {_fmt_mib(sz)})"
                )

    if violations:
        raise RuntimeError(
            "HARD SAFETY AUDIT FAILED on publish_kit/github_export/:\n  - "
            + "\n  - ".join(violations[:25])
        )
    if file_count < 200:
        raise RuntimeError(f"GitHub export unexpectedly sparse: {file_count} files")

    print(
        f"      PASSED: {file_count} files ({_fmt_mib(total_bytes)} total), "
        f"0 forbidden paths, max file {max_rel} ({_fmt_mib(max_bytes)} < 35 MiB)."
    )
    return {
        "file_count": file_count,
        "total_bytes": total_bytes,
        "max_file_rel": max_rel,
        "max_file_bytes": max_bytes,
    }


def init_single_commit_git_export(commit_message: str) -> str:
    print("[4/5] Initializing fresh single-commit `main` git repo in publish_kit/github_export/ ...")
    git_dir = EXPORT_DIR / ".git"
    if git_dir.exists():
        shutil.rmtree(git_dir)

    _run(["git", "-C", str(EXPORT_DIR), "init", "-b", "main"], check=True)
    _run(["git", "-C", str(EXPORT_DIR), "add", "."], check=True)
    _run(
        [
            "git",
            "-C",
            str(EXPORT_DIR),
            "-c",
            f"user.name={GIT_AUTHOR_NAME}",
            "-c",
            f"user.email={GIT_AUTHOR_EMAIL}",
            "commit",
            "-m",
            commit_message,
        ],
        check=True,
    )

    branch = _run(
        ["git", "-C", str(EXPORT_DIR), "rev-parse", "--abbrev-ref", "HEAD"], check=True
    ).stdout.strip()
    count = int(
        _run(["git", "-C", str(EXPORT_DIR), "rev-list", "--count", "HEAD"], check=True).stdout.strip()
    )
    sha = _run(["git", "-C", str(EXPORT_DIR), "rev-parse", "--short", "HEAD"], check=True).stdout.strip()
    status = _run(["git", "-C", str(EXPORT_DIR), "status", "--porcelain"], check=True).stdout.strip()

    if branch != "main" or count != 1 or status:
        raise RuntimeError(
            f"Git export invariant failed: branch={branch!r}, commits={count}, dirty={bool(status)}"
        )

    # Double-check tracked files against forbidden list
    tracked = _run(["git", "-C", str(EXPORT_DIR), "ls-files"], check=True).stdout.splitlines()
    bad_tracked = [t for t in tracked if _is_forbidden_rel(t, is_dir=False)]
    if bad_tracked:
        raise RuntimeError(f"Forbidden files tracked in git export: {bad_tracked[:10]}")

    print(
        f"      PASSED: branch `{branch}`, {count} commit ({sha}), {len(tracked)} tracked files, clean tree."
    )
    return sha


def rebuild_and_audit_cloudflare(
    *,
    releases_base_url: str | None = None,
    zenodo_doi: str | None = None,
) -> dict[str, Any]:
    print("[5/5] Rebuilding & auditing publish_kit/cloudflare_pages/ ...")
    cmd = [sys.executable, "-B", str(BUILD_KIT_SCRIPT)]
    if releases_base_url:
        cmd.extend(["--releases-base-url", releases_base_url])
    if zenodo_doi:
        cmd.extend(["--zenodo-doi", zenodo_doi])
    _run(cmd, cwd=REPO_ROOT, check=True)

    violations: list[str] = []
    file_count = 0
    total_bytes = 0
    max_bytes = 0
    max_rel = ""

    for fp in sorted(CF_DIR.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(CF_DIR).as_posix()
        sz = fp.stat().st_size
        file_count += 1
        total_bytes += sz
        if sz > max_bytes:
            max_bytes = sz
            max_rel = rel
        if sz >= CF_MAX_FILE_BYTES:
            violations.append(f"FILE >= 25 MiB: {rel} ({_fmt_mib(sz)})")
        if _is_forbidden_rel(rel, is_dir=False):
            violations.append(f"FORBIDDEN FILE: {rel}")

    cf_giscus = CF_DIR / "public_edition" / "giscus_config.json"
    if cf_giscus.exists():
        violations.append("FORBIDDEN public_edition/giscus_config.json present in Cloudflare bundle")

    if violations:
        raise RuntimeError(
            "Cloudflare Pages bundle audit FAILED:\n  - " + "\n  - ".join(violations[:20])
        )

    v21_ok = _verify_sha256_manifest(V21_SHA256)
    print(
        f"      PASSED: {file_count} files ({_fmt_mib(total_bytes)}), "
        f"max file {max_rel} ({_fmt_mib(max_bytes)} < 25 MiB), V21 {v21_ok}/{v21_ok} OK."
    )
    return {
        "file_count": file_count,
        "total_bytes": total_bytes,
        "max_file_rel": max_rel,
        "max_file_bytes": max_bytes,
        "v21_ok": v21_ok,
    }


def check_cli_readiness_readonly() -> dict[str, str]:
    gh_status = "missing"
    if shutil.which("gh"):
        res = _run(["gh", "auth", "status"], check=False)
        gh_status = "authenticated" if res.returncode == 0 else "not-authenticated"
    npx_ver = "missing"
    if shutil.which("npx"):
        res = _run(["npx", "--version"], check=False)
        if res.returncode == 0:
            npx_ver = res.stdout.strip()
    return {"gh": gh_status, "npx": npx_ver}


def _smoke_test_urls(urls: list[str]) -> None:
    print("      Smoke-testing live HTTPS endpoints...")
    for url in urls:
        req = urllib.request.Request(url, headers={"User-Agent": "voynich-blind-study-publisher/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                code = getattr(resp, "status", 200)
                if code != 200:
                    raise RuntimeError(f"Smoke test non-200 ({code}) for {url}")
                print(f"        [HTTP {code}] {url}")
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Smoke test failed for {url}: {exc}") from exc


def _save_state(updates: dict[str, Any]) -> None:
    state = _load_json_if_exists(STATE_FILE)
    state.update(updates)
    state["updated_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _atomic_write_json(STATE_FILE, state)


# ---------------------------------------------------------------------------
# Modes: --dry-run, --stage-a, --stage-b, --set-doi
# ---------------------------------------------------------------------------


def run_dry_run(repo_slug: str, cf_project: str, skip_tests: bool) -> int:
    print("=" * 78)
    print("Beinecke MS 408 — Automated Publishing Engine (LOCAL DRY-RUN — ZERO REMOTE CALLS)")
    print("=" * 78)
    run_preflight(skip_tests=skip_tests)
    stage_spotless_github_export()
    gh_audit = audit_github_export()
    sha = init_single_commit_git_export(
        f"Release {RELEASE_TAG}: Unmasking the Voynich Manuscript (Beinecke MS 408) — Bilingual Open-Science Edition"
    )
    cf_audit = rebuild_and_audit_cloudflare()
    tools = check_cli_readiness_readonly()

    print("\n" + "=" * 78)
    print("DRY-RUN SUMMARY — 100% READY (NO REMOTE PUSH OR DEPLOY PERFORMED)")
    print("=" * 78)
    print(f"  Target GitHub Repo:      https://github.com/{repo_slug}")
    print(f"  Target Cloudflare Site:  https://{cf_project}.pages.dev")
    print(
        f"  GitHub Export Staging:   {gh_audit['file_count']} files ({_fmt_mib(gh_audit['total_bytes'])}), "
        f"single commit `{sha}` on `main`, max {gh_audit['max_file_rel']} ({_fmt_mib(gh_audit['max_file_bytes'])})"
    )
    print(
        f"  Cloudflare Bundle:       {cf_audit['file_count']} files ({_fmt_mib(cf_audit['total_bytes'])}), "
        f"max {cf_audit['max_file_rel']} ({_fmt_mib(cf_audit['max_file_bytes'])})"
    )
    print(f"  CLI Readiness (RO):      gh={tools['gh']} · npx={tools['npx']}")
    print("\nNext commands ONLY when you are ready to publish live:")
    print("  Stage A (GitHub + Cloudflare Pages):                         ./scripts/publish_all.sh --stage-a")
    print("  Stage B (Release v1.0.0 + Heavy PDF Offload after Zenodo):   ./scripts/publish_all.sh --stage-b")
    print("  Stamp Zenodo DOI (after Zenodo mints DOI):                   ./scripts/publish_all.sh --set-doi 10.5281/zenodo.<ID>")
    return 0


def _ensure_github_repo(repo_slug: str, homepage: str) -> None:
    view = _run(["gh", "repo", "view", repo_slug], check=False)
    if view.returncode != 0:
        print(f"      Creating public GitHub repository {repo_slug} ...")
        _run(
            [
                "gh",
                "repo",
                "create",
                repo_slug,
                "--public",
                "--description",
                REPO_DESCRIPTION,
                "--homepage",
                homepage,
            ],
            check=True,
        )
    else:
        print(f"      Repository {repo_slug} already exists (idempotent reuse).")

    edit_cmd = [
        "gh",
        "repo",
        "edit",
        repo_slug,
        "--description",
        REPO_DESCRIPTION,
        "--homepage",
        homepage,
    ]
    for topic in REPO_TOPICS:
        edit_cmd.extend(["--add-topic", topic])
    _run(edit_cmd, check=True)


def _push_export_main(repo_slug: str, commit_message: str | None = None) -> None:
    remote_url = f"https://github.com/{repo_slug}.git"
    rem = _run(["git", "-C", str(EXPORT_DIR), "remote", "get-url", "origin"], check=False)
    if rem.returncode != 0:
        _run(["git", "-C", str(EXPORT_DIR), "remote", "add", "origin", remote_url], check=True)
    else:
        _run(["git", "-C", str(EXPORT_DIR), "remote", "set-url", "origin", remote_url], check=True)

    # If origin/main already exists, create a clean fast-forward commit on top of origin/main
    # instead of rewriting public history!
    ls_rem = _run(
        ["git", "-C", str(EXPORT_DIR), "ls-remote", "--heads", "origin", "main"],
        check=False,
    )
    if ls_rem.returncode == 0 and ls_rem.stdout.strip():
        _run(["git", "-C", str(EXPORT_DIR), "fetch", "origin", "main"], check=True)
        _run(["git", "-C", str(EXPORT_DIR), "reset", "--soft", "origin/main"], check=True)
        diff_chk = _run(["git", "-C", str(EXPORT_DIR), "diff", "--cached", "--quiet"], check=False)
        if diff_chk.returncode != 0:
            _run(
                [
                    "git",
                    "-C",
                    str(EXPORT_DIR),
                    "-c",
                    f"user.name={GIT_AUTHOR_NAME}",
                    "-c",
                    f"user.email={GIT_AUTHOR_EMAIL}",
                    "commit",
                    "-m",
                    commit_message or "Update public open-science release metadata",
                ],
                check=True,
            )
    _run(["git", "-C", str(EXPORT_DIR), "push", "-u", "origin", "main"], check=True)


def _deploy_cloudflare_pages(cf_project: str, ensure_project: bool = False) -> None:
    if ensure_project:
        create_res = _run(
            ["npx", "wrangler", "pages", "project", "create", cf_project, "--production-branch=main", "--force"],
            check=False,
        )
        if create_res.returncode != 0:
            combined = f"{create_res.stdout}\n{create_res.stderr}".lower()
            if "already exists" not in combined and "in use" not in combined:
                raise RuntimeError(
                    f"wrangler pages project create failed:\n{create_res.stdout}\n{create_res.stderr}"
                )
    _run(
        [
            "npx",
            "wrangler",
            "pages",
            "deploy",
            str(CF_DIR),
            f"--project-name={cf_project}",
            "--branch=main",
            "--force",
        ],
        check=True,
    )


def run_stage_a(repo_slug: str, cf_project: str, skip_tests: bool) -> int:
    homepage = f"https://{cf_project}.pages.dev"
    print("=" * 78)
    print(f"STAGE A — LIVE PUBLISH ({repo_slug} + Cloudflare Pages {cf_project})")
    print("=" * 78)

    run_preflight(skip_tests=skip_tests)

    print("[Stage A] Building & auditing spotless GitHub export and Cloudflare Pages bundle...")
    state = _load_json_if_exists(STATE_FILE)
    existing_doi = state.get("zenodo_doi") or None
    rebuild_and_audit_cloudflare(
        zenodo_doi=existing_doi if existing_doi and ZENODO_DOI_RE.match(existing_doi) else None
    )
    stage_spotless_github_export()
    audit_github_export()
    commit_msg = (
        f"Release {RELEASE_TAG}: Unmasking the Voynich Manuscript (Beinecke MS 408) — "
        "Bilingual Open-Science Edition"
    )
    init_single_commit_git_export(commit_msg)

    print("[Stage A] Creating/configuring public GitHub repo & pushing spotless main...")
    _ensure_github_repo(repo_slug, homepage)
    _push_export_main(repo_slug, commit_message=commit_msg)

    print("[Stage A] Deploying to Cloudflare Pages ($0 static unlimited)...")
    _deploy_cloudflare_pages(cf_project, ensure_project=True)

    _smoke_test_urls(
        [
            f"{homepage}/",
            f"{homepage}/public_edition/index.html",
            f"{homepage}/og-preview.jpg",
            f"{homepage}/atlas/translations.html",
        ]
    )
    _save_state(
        {
            "stage_a_done": True,
            "repo": repo_slug,
            "cf_project": cf_project,
            "homepage": homepage,
        }
    )

    print("\n" + "=" * 78)
    print("STAGE A COMPLETE! Complete this 1 quick browser click (~15 seconds):")
    print("=" * 78)
    print("  1. Enable Zenodo GitHub webhook (toggle ON for voynich-blind-study):")
    print("       https://zenodo.org/account/settings/github/")
    print("\nOnce Zenodo toggle is ON, run Stage B:")
    print("  ./scripts/publish_all.sh --stage-b")
    return 0


def run_stage_b(repo_slug: str, cf_project: str) -> int:
    homepage = f"https://{cf_project}.pages.dev"
    releases_base_url = f"https://github.com/{repo_slug}/releases/download/{RELEASE_TAG}/"

    print("=" * 78)
    print(f"STAGE B — GITHUB RELEASE {RELEASE_TAG} + VIRAL-PROOF CLOUDFLARE REDEPLOY")
    print("=" * 78)

    _verify_sha256_manifest(V18_SHA256, expected_min_ok=23)
    _verify_sha256_manifest(V20_SHA256, expected_min_ok=12)
    _verify_sha256_manifest(V21_SHA256)

    missing_assets = [a for a in STAGE_B_RELEASE_ASSETS if not (REPO_ROOT / a).is_file()]
    if missing_assets:
        raise FileNotFoundError(f"Missing Stage B release assets: {missing_assets}")

    release_title = (
        f"{RELEASE_TAG} — Unmasking the Voynich Manuscript (Beinecke MS 408) "
        "Bilingual Public Edition (EN / FR-CA)"
    )
    release_notes = (
        "18-Phase Independent Blind Computational & Forensic Investigation directed by "
        "Sébastien Bernard. Includes 638/638 permanently frozen Chamber-1 blind tests, "
        "English & Canadian French illustrated PDFs, 57-page archival blind monograph "
        "(MANUSCRIPT_MONOGRAPH.pdf), and 100% offline bilingual share pack "
        "(VOYNICH_BILINGUAL_SHARE_PACK_V20.zip). "
        "Source facsimile: Beinecke MS 408 (ID 2002046), Beinecke Rare Book and Manuscript "
        "Library, Yale University. This is an exploration, not a declaration of discovery."
    )

    view_rel = _run(["gh", "release", "view", RELEASE_TAG, "--repo", repo_slug], check=False)
    if view_rel.returncode != 0:
        print(f"[Stage B] Creating GitHub Release {RELEASE_TAG} with {len(STAGE_B_RELEASE_ASSETS)} assets...")
        _run(
            [
                "gh",
                "release",
                "create",
                RELEASE_TAG,
                *[str(REPO_ROOT / a) for a in STAGE_B_RELEASE_ASSETS],
                "--repo",
                repo_slug,
                "--title",
                release_title,
                "--notes",
                release_notes,
            ],
            check=True,
        )
    else:
        print(f"[Stage B] Release {RELEASE_TAG} already exists; uploading/clobbering assets idempotently...")
        _run(
            [
                "gh",
                "release",
                "upload",
                RELEASE_TAG,
                *[str(REPO_ROOT / a) for a in STAGE_B_RELEASE_ASSETS],
                "--repo",
                repo_slug,
                "--clobber",
            ],
            check=True,
        )

    state = _load_json_if_exists(STATE_FILE)
    existing_doi = state.get("zenodo_doi") or None

    print(f"[Stage B] Rebuilding Cloudflare Pages with --releases-base-url {releases_base_url} ...")
    rebuild_and_audit_cloudflare(
        releases_base_url=releases_base_url,
        zenodo_doi=existing_doi if existing_doi and ZENODO_DOI_RE.match(existing_doi) else None,
    )
    _deploy_cloudflare_pages(cf_project, ensure_project=False)

    _smoke_test_urls(
        [
            f"{homepage}/",
            f"{homepage}/public_edition/index.html",
            f"{homepage}/monograph-download.html",
            f"{homepage}/VOYNICH_QUICK_STORY_EN.pdf",
            f"{homepage}/VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
        ]
    )
    _save_state(
        {
            "stage_b_done": True,
            "release_tag": RELEASE_TAG,
            "releases_base_url": releases_base_url,
        }
    )

    print("\n" + "=" * 78)
    print("STAGE B COMPLETE!")
    print("=" * 78)
    print(f"  GitHub Release:  https://github.com/{repo_slug}/releases/tag/{RELEASE_TAG}")
    print(f"  Cloudflare Site: {homepage}")
    print("\nWait ~1–2 minutes for Zenodo to mint your DOI, then run:")
    print("  ./scripts/publish_all.sh --set-doi 10.5281/zenodo.<ID>")
    return 0


def run_set_doi(doi: str, repo_slug: str, cf_project: str, dry_run: bool) -> int:
    clean_doi = doi.strip()
    if not ZENODO_DOI_RE.match(clean_doi):
        print(
            f"ERROR: Invalid Zenodo DOI {doi!r}. Expected exact format: 10.5281/zenodo.<digits> "
            "(regex ^10\\.5281/zenodo\\.\\d+$).",
            file=sys.stderr,
        )
        return 2

    state = _load_json_if_exists(STATE_FILE)
    releases_base_url = state.get("releases_base_url") or None

    print("=" * 78)
    print(f"STAMP ZENODO DOI: {clean_doi} ({'LOCAL DRY-RUN' if dry_run else 'LIVE UPDATE'})")
    print("=" * 78)

    rebuild_and_audit_cloudflare(
        releases_base_url=releases_base_url,
        zenodo_doi=clean_doi,
    )
    stage_spotless_github_export()
    audit_github_export()
    doi_commit_msg = f"Stamp Zenodo archival DOI {clean_doi} across citation metadata and public portal"
    init_single_commit_git_export(doi_commit_msg)

    if dry_run:
        print(f"DRY-RUN complete: DOI {clean_doi} stamped locally; no git push or deploy performed.")
        return 0

    print("[DOI] Pushing updated metadata to GitHub & redeploying Cloudflare Pages...")
    _push_export_main(repo_slug, commit_message=doi_commit_msg)
    _deploy_cloudflare_pages(cf_project, ensure_project=False)
    _save_state({"zenodo_doi": clean_doi})
    print(f"LIVE DOI UPDATE COMPLETE: https://doi.org/{clean_doi}")
    return 0


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Turnkey Automated Publishing Engine for Beinecke MS 408 (GitHub, Zenodo, Cloudflare Pages)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="DEFAULT safe local mode: pre-flight audit, spotless GitHub export, CF bundle audit (zero remote changes).",
    )
    parser.add_argument(
        "--stage-a",
        action="store_true",
        help="LIVE Stage A: build & audit spotless GitHub export, create/push repo, deploy Cloudflare Pages.",
    )
    parser.add_argument(
        "--stage-b",
        action="store_true",
        help="LIVE Stage B: create GitHub Release v1.0.0 with heavy archival assets & redeploy Cloudflare Pages with offload.",
    )
    parser.add_argument(
        "--set-doi",
        metavar="DOI",
        default=None,
        help="Stamp live Zenodo DOI (validated against ^10\\.5281/zenodo\\.\\d+$) into README.md, CITATION.cff, and monograph-download.html.",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip unittest discover during pre-flight integrity gate.",
    )
    parser.add_argument(
        "--repo",
        default=DEFAULT_REPO,
        help=f"Target GitHub repository slug (default: {DEFAULT_REPO}).",
    )
    parser.add_argument(
        "--project-name",
        default=DEFAULT_CF_PROJECT,
        help=f"Target Cloudflare Pages project name (default: {DEFAULT_CF_PROJECT}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    live_modes = sum([bool(args.stage_a), bool(args.stage_b), bool(args.set_doi)])
    if live_modes > 1:
        print("ERROR: Choose at most one of --stage-a, --stage-b, or --set-doi.", file=sys.stderr)
        return 2

    if args.set_doi is not None:
        return run_set_doi(args.set_doi, args.repo, args.project_name, dry_run=bool(args.dry_run))
    if args.stage_a:
        if args.dry_run:
            print("ERROR: Cannot combine --stage-a with --dry-run.", file=sys.stderr)
            return 2
        return run_stage_a(args.repo, args.project_name, skip_tests=bool(args.skip_tests))
    if args.stage_b:
        if args.dry_run:
            print("ERROR: Cannot combine --stage-b with --dry-run.", file=sys.stderr)
            return 2
        return run_stage_b(args.repo, args.project_name)

    # Default mode: strictly local --dry-run
    return run_dry_run(args.repo, args.project_name, skip_tests=bool(args.skip_tests))


if __name__ == "__main__":
    raise SystemExit(main())
