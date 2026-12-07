"""Export a clean, portable ZIP archive containing the tracked repo, engines, toolkit, and Claude config."""

import argparse
from pathlib import Path
import subprocess
import sys
import zipfile

_REPO_DIR = str(Path(__file__).resolve().parent.parent)
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

from toolkit.paths import REPO_DIR


def collect_repo_files() -> list[Path]:
    res = subprocess.run(
        ["git", "ls-files"],
        cwd=str(REPO_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    files = []
    for rel in res.stdout.splitlines():
        rel = rel.strip()
        if not rel:
            continue
        p = REPO_DIR / rel
        if p.is_file():
            files.append(p)
    return files


def export_zip(out_zip: Path, include_prerendered_mp4: bool = False) -> dict:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    files = collect_repo_files()
    written = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in files:
            rel = f.relative_to(REPO_DIR)
            # Never leak browser profiles, cookies, or DB files even if tracked accidentally
            rel_posix = rel.as_posix()
            if rel_posix.startswith("data/sessions/") and rel.name != ".gitkeep":
                continue
            if rel_posix.endswith((".db", "_cookies.json")):
                continue
            zf.write(f, arcname=rel_posix)
            written += 1

        if include_prerendered_mp4:
            out_dir = Path(r"C:\MediaMCNA\Video\_engine\out")
            if out_dir.exists():
                for mp4 in sorted(out_dir.glob("MCNA_*_1080x1920.mp4")):
                    zf.write(mp4, arcname=f"engines/video/out/{mp4.name}")
                    written += 1

    size_mb = round(out_zip.stat().st_size / (1024 * 1024), 2)
    return {"zip_path": str(out_zip), "files_count": written, "size_mb": size_mb}


def main():
    parser = argparse.ArgumentParser(description="Create portable workflow ZIP package")
    parser.add_argument("--out", default="dist/mcna-autoposter-claude-bundle.zip")
    parser.add_argument("--include-mp4", action="store_true", help="Also bundle pre-rendered MP4s from C:\\MediaMCNA\\Video\\_engine\\out")
    args = parser.parse_args()

    out_p = Path(args.out)
    if not out_p.is_absolute():
        out_p = REPO_DIR / out_p

    res = export_zip(out_p, include_prerendered_mp4=args.include_mp4)
    print(f"Exported portable bundle: {res['zip_path']} ({res['files_count']} files, {res['size_mb']} MB)")


if __name__ == "__main__":
    main()
