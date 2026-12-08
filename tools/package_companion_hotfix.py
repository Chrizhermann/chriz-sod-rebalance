#!/usr/bin/env python3
"""Package the standalone Windows WeiDU hotfix for carried SoD/BG1 companion continuity."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MOD_SRC = ROOT / "chriz-sod-remix"
LIVE_PATCH = ROOT / "live-patch"
DEFAULT_OUTPUT = ROOT / "dist" / "CSR_COMPANION_HOTFIX-v0.6.18-fix3-windows.zip"
LEGACY_OUTPUT = ROOT / "dist" / "CSR_COMPANION_HOTFIX-v0.6.18-windows.zip"

PAYLOAD_LIBS = (
    "overwrite.tpa",
    "overwrite_2da.tpa",
    "comp110_aliases.tpa",
    "comp110_field.tpa",
    "comp110_sites.tpa",
    "comp110_continuity.tpa",
    "comp115.tpa",
    "csr115_dialog.tpa",
    "comp256_world.tpa",
    "comp256_timer.tpa",
    "comp198.tpa",
    "comp198_skie.tpa",
    "comp198_seed.tpa",
    "comp198_cameos.tpa",
    "comp197_potions.tpa",
)

PAYLOAD_BAFS = (
    "skip0101.baf",
    "skip0108.baf",
    "skip0110.baf",
    "skip0111.baf",
    "skip1000.baf",
    "skip2000_khalid.baf",
    "skip2000.baf",
    "skip2100.baf",
    "skip7000.baf",
    "skip7100.baf",
    "csr110_met.baf",
    "csr110_bdparty.baf",
    "csr110_bd1000.baf",
    "csr110_bd7100.baf",
    "rasaad1k.baf",
    "csr115jn.baf",
    "csr198cp.baf",
    "csr198np.baf",
    "csr198pl.baf",
    "csr198rg.baf",
    "csrskixp.baf",
)

PAYLOAD_DLGS = (
    "csr110sh.d",
    "csr115.d",
    "csr115-party-fallback.d",
    "csr198np.d",
    "csr198sk.d",
)

PAYLOAD_TRAS = (
    "csr115.tra",
    "csr115fl.tra",
    "csr115script.tra",
    "comp198.tra",
    "csr198sk.tra",
)


def resolve_weidu(explicit: str | None) -> Path:
    candidates = [
        Path(explicit) if explicit else None,
        Path(os.environ["WEIDU_EXE"]) if os.environ.get("WEIDU_EXE") else None,
        *[parent / "chriz-bg-rebalance" / "weidu.exe" for parent in ROOT.parents[:3]],
    ]
    for candidate in candidates:
        if candidate and candidate.is_file():
            return candidate
    found = shutil.which("weidu")
    if found:
        return Path(found)
    raise FileNotFoundError("Could not find weidu.exe; pass --weidu or set WEIDU_EXE")


def resolve_weidu_license() -> Path | None:
    candidates = []
    for parent in ROOT.parents[:3]:
        candidates.append(parent / "chriz-bg-rebalance" / ".worktrees" / "challenge-mode-wave1" / "WEIDU-LICENSE.txt")
        candidates.append(parent / "chriz-bg-rebalance" / "WEIDU-LICENSE.txt")
        candidates.append(parent / "chriz-bg-rebalance" / "LICENSE")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def build_package(output_zip: Path, weidu_exe: Path) -> tuple[Path, Path]:
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(weidu_exe, "setup-csr_companion_hotfix.exe")
        weidu_license = resolve_weidu_license()
        if weidu_license:
            zf.write(weidu_license, "WEIDU-LICENSE.txt")

        for top_name in ("Install-Patch.bat", "Uninstall-Patch.bat", "README.md"):
            zf.write(LIVE_PATCH / top_name, top_name)

        zf.write(
            LIVE_PATCH / "CSR_COMPANION_HOTFIX" / "setup-csr_companion_hotfix.tp2",
            "CSR_COMPANION_HOTFIX/setup-csr_companion_hotfix.tp2",
        )
        zf.write(
            LIVE_PATCH / "CSR_COMPANION_HOTFIX" / "languages" / "english" / "setup.tra",
            "CSR_COMPANION_HOTFIX/languages/english/setup.tra",
        )

        for lib_name in PAYLOAD_LIBS:
            zf.write(MOD_SRC / "lib" / lib_name, f"CSR_COMPANION_HOTFIX/payload/lib/{lib_name}")
        for baf_name in PAYLOAD_BAFS:
            zf.write(MOD_SRC / "baf" / baf_name, f"CSR_COMPANION_HOTFIX/payload/baf/{baf_name}")
        for baf_path in sorted((MOD_SRC / "baf" / "csr115").glob("*.baf")):
            zf.write(baf_path, f"CSR_COMPANION_HOTFIX/payload/baf/csr115/{baf_path.name}")
        for dlg_name in PAYLOAD_DLGS:
            zf.write(MOD_SRC / "dlg" / dlg_name, f"CSR_COMPANION_HOTFIX/payload/dlg/{dlg_name}")
        for tra_name in PAYLOAD_TRAS:
            zf.write(
                MOD_SRC / "languages" / "english" / tra_name,
                f"CSR_COMPANION_HOTFIX/payload/languages/english/{tra_name}",
            )

    sha_path = output_zip.with_suffix(output_zip.suffix + ".sha256")
    digest = hashlib.sha256(output_zip.read_bytes()).hexdigest()
    sha_path.write_text(f"{digest} *{output_zip.name}\n", encoding="ascii")
    return output_zip, sha_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weidu", help="Path to weidu.exe")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Output ZIP path")
    args = parser.parse_args()
    output_path = Path(args.output)
    zip_path, sha_path = build_package(output_path, resolve_weidu(args.weidu))
    print(f"Built {zip_path} ({zip_path.stat().st_size} bytes)")
    print(f"SHA256 {sha_path}: {sha_path.read_text(encoding='ascii').strip()}")
    if output_path == DEFAULT_OUTPUT:
        LEGACY_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(zip_path, LEGACY_OUTPUT)
        legacy_sha = LEGACY_OUTPUT.with_suffix(LEGACY_OUTPUT.suffix + ".sha256")
        digest = hashlib.sha256(LEGACY_OUTPUT.read_bytes()).hexdigest()
        legacy_sha.write_text(f"{digest} *{LEGACY_OUTPUT.name}\n", encoding="ascii")
        print(f"Built {legacy_sha.with_suffix('')} ({LEGACY_OUTPUT.stat().st_size} bytes)")
        print(f"SHA256 {legacy_sha}: {legacy_sha.read_text(encoding='ascii').strip()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
