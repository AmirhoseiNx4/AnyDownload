"""Build the self-contained Portable EXE and per-user Setup installer."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "5.0"
APP_SOURCE = ROOT / "downloading.py"
ICON = ROOT / "AnyDownload.ico"
TRAY_IMAGE = ROOT / "AnyDownload.png"
DIST = ROOT / "dist"
BUILD = ROOT / "build"
FFMPEG_URL = "https://github.com/GyanD/codexffmpeg/releases/download/7.1/ffmpeg-7.1-essentials_build.7z"
FFMPEG_ARCHIVE_SHA256 = "4D903DA24C1C07EE72E08A38689327AB0593DA9D8802BEAE2FC50868C0C04CFE"
FFMPEG_EXE_SHA256 = "2CE797A0F88D7F067180338FB227F7B1928EA727BD9A4D7A1D022F7C52AF71A3"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def run(args: list[str], *, timeout: int = 900, env: dict | None = None) -> None:
    print("+", subprocess.list2cmdline([str(arg) for arg in args]), flush=True)
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True, timeout=timeout, env=env)


def locate_7zip() -> Path:
    candidates = [
        os.environ.get("SEVEN_ZIP_EXE"), shutil.which("7z"),
        r"C:\Program Files\7-Zip\7z.exe",
        r"C:\Program Files (x86)\7-Zip\7z.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    raise FileNotFoundError("7-Zip is required to extract the pinned FFmpeg archive.")


def locate_iscc() -> Path:
    candidates = [
        os.environ.get("INNO_SETUP_COMPILER"), os.environ.get("ISCC_PATH"),
        shutil.which("ISCC.exe"),
        r"C:\Program Files\Inno Setup 7\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 7\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    raise FileNotFoundError("Inno Setup ISCC.exe was not found. Set INNO_SETUP_COMPILER.")


def ensure_ffmpeg() -> Path:
    override = os.environ.get("FFMPEG_PATH")
    if override:
        executable = Path(override).expanduser().resolve()
        if not executable.is_file():
            raise FileNotFoundError(executable)
    else:
        cache = BUILD / "third_party" / "ffmpeg-7.1"
        executable = cache / "ffmpeg.exe"
        if not executable.is_file():
            cache.mkdir(parents=True, exist_ok=True)
            archive = cache / "ffmpeg-7.1-essentials_build.7z"
            if not archive.is_file() or sha256(archive) != FFMPEG_ARCHIVE_SHA256:
                print("Downloading pinned FFmpeg 7.1 Essentials archive…", flush=True)
                request = urllib.request.Request(
                    FFMPEG_URL, headers={"User-Agent": f"AnyDownload-Build/{VERSION}"}
                )
                with urllib.request.urlopen(request, timeout=120) as response, archive.open("wb") as output:
                    shutil.copyfileobj(response, output)
            if sha256(archive) != FFMPEG_ARCHIVE_SHA256:
                raise RuntimeError("FFmpeg archive SHA-256 verification failed.")
            extracted = cache / "extracted"
            if extracted.exists():
                shutil.rmtree(extracted)
            extracted.mkdir(parents=True)
            run([str(locate_7zip()), "x", "-y", str(archive), f"-o{extracted}"], timeout=300)
            matches = list(extracted.rglob("ffmpeg.exe"))
            if not matches:
                raise FileNotFoundError("ffmpeg.exe was not found in the verified archive.")
            shutil.copy2(matches[0], executable)
            shutil.rmtree(extracted, ignore_errors=True)
    if sha256(executable) != FFMPEG_EXE_SHA256:
        raise RuntimeError("FFmpeg executable SHA-256 verification failed.")
    print("Verified FFmpeg:", executable, sha256(executable), flush=True)
    return executable


def verify_assets() -> None:
    for asset in (APP_SOURCE, ICON, TRAY_IMAGE, ROOT / "packaging" / "installer.iss", ROOT / "packaging" / "version_info.txt"):
        if not asset.is_file():
            raise FileNotFoundError(asset)
    from PIL import Image
    with Image.open(ICON) as icon:
        sizes = set(icon.info.get("sizes", set()))
        required = {(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)}
        if not required.issubset(sizes):
            raise RuntimeError(f"Application icon is missing required sizes: {sorted(required - sizes)}")
    with Image.open(TRAY_IMAGE) as image:
        if image.size != (256, 256):
            raise RuntimeError(f"Unexpected tray image dimensions: {image.size}")


def build_portable(ffmpeg: Path) -> Path:
    for folder in (DIST, BUILD / "pyinstaller", BUILD / "spec"):
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True, exist_ok=True)
    exe = DIST / "AnyDownload-Portable.exe"
    args = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "AnyDownload-Portable", "--distpath", str(DIST),
        "--workpath", str(BUILD / "pyinstaller"), "--specpath", str(BUILD / "spec"),
        "--icon", str(ICON), "--version-file", str(ROOT / "packaging" / "version_info.txt"),
        "--add-data", f"{ICON};.", "--add-data", f"{TRAY_IMAGE};.", "--add-binary", f"{ffmpeg};.",
        "--collect-all", "yt_dlp", "--collect-all", "pystray", "--collect-all", "PIL", "--collect-all", "certifi",
        "--hidden-import", "pystray._win32", "--hidden-import", "win32api", "--hidden-import", "win32con",
        "--hidden-import", "win32gui", "--hidden-import", "win32timezone", "--hidden-import", "pywintypes",
        "--hidden-import", "pythoncom", str(APP_SOURCE),
    ]
    run(args, timeout=1200)
    if not exe.is_file() or exe.stat().st_size < 30 * 1024 * 1024:
        raise RuntimeError("Portable EXE is missing or unexpectedly small.")
    report_path = BUILD / "portable-selftest.json"
    report_path.unlink(missing_ok=True)
    env = os.environ.copy()
    env["ANYDOWNLOAD_SELFTEST_FILE"] = str(report_path)
    run([str(exe), "--self-test"], timeout=240, env=env)
    if not report_path.is_file():
        raise RuntimeError("Portable self-test did not write its report.")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("version") != VERSION or not report.get("success"):
        raise RuntimeError(f"Portable self-test failed: {report}")
    print("Portable self-test: PASS", json.dumps(report, ensure_ascii=False), flush=True)
    return exe


def build_setup() -> Path:
    run([str(locate_iscc()), "/Qp", str(ROOT / "packaging" / "installer.iss")], timeout=600)
    setup = DIST / "AnyDownload-Setup.exe"
    if not setup.is_file() or setup.stat().st_size < 10 * 1024 * 1024:
        raise RuntimeError("Setup EXE is missing or unexpectedly small.")
    return setup


def main() -> int:
    if sys.platform != "win32":
        raise SystemExit("Windows is required to build the Portable and Setup executables.")
    verify_assets()
    ffmpeg = ensure_ffmpeg()
    portable = build_portable(ffmpeg)
    setup = build_setup()
    print("\nBUILD SUCCESS", flush=True)
    for path in (portable, setup):
        print(f"{path.name}\t{path.stat().st_size:,} bytes\tSHA256 {sha256(path)}", flush=True)
    print("Output directory:", DIST, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
