<p align="center">
  <img src="AnyDownload.png" alt="AnyDownload" width="96">
</p>

<h1 align="center">AnyDownload 5.0</h1>
<p align="center"><strong>A compact, self-contained Windows video and audio downloader.</strong></p>
<p align="center">Paste a link, choose a format and quality, and save the result directly to your PC.</p>

<p align="center">
  <a href="https://github.com/AmirhoseiNx4/AnyDownload/releases/latest"><strong>Download Setup</strong></a>
  ·
  <a href="https://github.com/AmirhoseiNx4/AnyDownload/releases/latest"><strong>Download Portable</strong></a>
  ·
  <a href="README.fa.md">راهنمای فارسی</a>
</p>

<p align="center">
  <a href="https://github.com/AmirhoseiNx4/AnyDownload/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/AmirhoseiNx4/AnyDownload/tests.yml?branch=main&label=tests" alt="Automated tests"></a>
  <a href="https://img.shields.io/github/v/release/AmirhoseiNx4/AnyDownload?label=latest%20release"><img src="https://img.shields.io/github/v/release/AmirhoseiNx4/AnyDownload?label=latest%20release" alt="Latest release"></a>
  <a href="https://img.shields.io/github/license/AmirhoseiNx4/AnyDownload"><img src="https://img.shields.io/github/license/AmirhoseiNx4/AnyDownload" alt="GPL-3.0-or-later"></a>
</p>

## Features

- Download supported video and audio URLs through yt-dlp.
- Video choices: Original, 1080p, 720p, and 480p (depending on the source).
- Audio choices: standard MP3 bitrates of 128, 192, 256, and 320 kbps, or original audio.
- Pause, resume, and stop controls with progress, speed, and estimated size.
- Optional browser-session selection for public YouTube verification when anonymous access is blocked (Firefox, Chrome, Edge, or Opera).
- System-tray operation, minimize-to-tray, always-on-top, and a Windows startup setting.
- Per-user settings and a consistent download folder on each Windows account.

## Windows downloads

The latest release contains exactly two packages:

| Package | Use it when |
| --- | --- |
| **[AnyDownload-Setup.exe](https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AnyDownload-Setup.exe)** | You want a normal per-user installation, Desktop and Start Menu shortcuts, an uninstaller, and startup launch minimized to the tray on a fresh install. |
| **[AnyDownload-Portable.exe](https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AnyDownload-Portable.exe)** | You want one executable that runs without installation or sidecar files. |

Both files are self-contained. FFmpeg 7.1 is bundled, so a separate Python or FFmpeg installation is not required.

## User folders

- **Settings:** `%APPDATA%\\AnyDownload`
- **Default downloads:** `%USERPROFILE%\Downloads\AnyDownload` (the local Downloads folder for the current Windows account).

The app creates the local Downloads folder and its `AnyDownload` subfolder automatically. Settings are per user and do not depend on the installation directory. The app migrates older `Data\\Roaming\\AnyDownload` settings and the former `Any Download` download folder without overwriting files with the same name.

Uninstalling the Setup package removes the application and shortcuts but keeps the user's settings and downloaded files.

## Requirements

- Windows 10 or Windows 11, 64-bit.
- Released binaries do not require Python or a separate FFmpeg installation.
- Supported websites and available formats depend on yt-dlp and may change over time.
- Use the application only for content you are legally permitted to download.

## Build from source

Use Python 3.12 on Windows. Install 7-Zip and Inno Setup 7.1.1, then run:

```powershell
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python build_windows.py
```

The build script downloads the pinned FFmpeg 7.1 Essentials archive when `FFMPEG_PATH` is not supplied, verifies its SHA-256, builds the single-file Portable executable, runs the bundled FFmpeg self-test, and compiles the Setup installer. You can set `FFMPEG_PATH` and `INNO_SETUP_COMPILER` to use local tools.

## Privacy and security

AnyDownload runs locally. It does not upload saved downloads or settings to an AnyDownload cloud service. Browser cookies are used only when the user selects a supported browser for the YouTube public-access fallback; never share browser profile data.

The published Windows executables are currently unsigned. Windows SmartScreen may display a warning. Review the source and release information before running downloaded files; do not disable Windows security protections to bypass a warning.

## Project information

- License: [GPL-3.0-or-later](LICENSE)
- Third-party notices and bundled FFmpeg license: [THIRD_PARTY.md](THIRD_PARTY.md)
- Security: [SECURITY.md](SECURITY.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- Issues: [GitHub Issues](https://github.com/AmirhoseiNx4/AnyDownload/issues)
