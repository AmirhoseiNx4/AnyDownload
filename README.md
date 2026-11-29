<p align="center">
  <img src="AmigaNLoad_header_logo.png" alt="AmigaNLoad" width="96">
</p>

<h1 align="center">AmigaNLoad</h1>
<p align="center"><strong>A compact Windows video and audio downloader.</strong></p>
<p align="center">Paste a link. Choose a format. Set the quality. Download and keep it organized.</p>

<p align="center">
  <a href="https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AmigaNLoad-Setup.exe"><strong>Download Setup</strong></a>
  ·
  <a href="https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AmigaNLoad-Portable.zip"><strong>Download Portable</strong></a>
  ·
  <a href="README.fa.md">راهنمای فارسی</a>
</p>

<p align="center">
  <a href="https://github.com/AmirhoseiNx4/AnyDownload/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/amirhoseinteras/downloading-desktop/tests.yml?branch=main&label=tests" alt="Automated tests"></a>
  <a href="https://img.shields.io/github/v/release/amirhoseinteras/downloading-desktop?label=latest%20release"><img src="https://img.shields.io/github/v/release/amirhoseinteras/downloading-desktop?label=latest%20release" alt="Latest release"></a>
  <a href="https://img.shields.io/github/license/amirhoseinteras/downloading-desktop"><img src="https://img.shields.io/github/license/amirhoseinteras/downloading-desktop" alt="GPL-3.0-or-later"></a>
</p>

## A straightforward downloader, without a complicated interface

AmigaNLoad is a small Windows desktop application for downloading supported online video and audio. It uses yt-dlp to inspect a link, show available media information, and download the selected format to a folder on your computer.

No account, subscription, or cloud library is required. The application runs on your Windows PC; an internet connection is needed to access the media source.

## What you can do

- **Paste or enter a link:** paste a URL from the clipboard or type it directly.
- **Preview media details:** automatically check the link and estimate the download size when source metadata is available.
- **Choose video quality:** Best, 1080p, 720p, or 480p.
- **Download audio:** choose MP3 320 kbps or the best available original audio.
- **Select where to save:** use the default folder or choose another location.
- **Follow the progress:** see download percentage, transfer speed, and completion or error status.
- **Keep a short history:** the app remembers the three most recent downloads, lets you retry a failed item, and opens a downloaded file when available.
- **Use supported browser sessions:** for content that requires login, choose a detected Firefox, Edge, Chrome, Brave, Vivaldi, Chromium, Opera, or Opera GX profile.
- **Stay compact:** a small, focused window keeps the main download controls together.

## Screenshots

The three image areas are reserved for real application screenshots. Replace these placeholders when the screenshots are supplied.

<p align="center">
  <img src="docs/screenshots/amiganload-main-placeholder.svg" alt="AmigaNLoad main window screenshot" width="32%">
  <img src="docs/screenshots/amiganload-format-placeholder.svg" alt="AmigaNLoad video and audio quality selection screenshot" width="32%">
  <img src="docs/screenshots/amiganload-history-placeholder.svg" alt="AmigaNLoad recent downloads screenshot" width="32%">
</p>

## Download for Windows

The latest release is designed to present only two downloads:

| Package | Choose this when | Download |
| --- | --- | --- |
| **Setup (.exe)** | You want a normal per-user installation with Desktop and Start Menu shortcuts and an uninstaller. | [AmigaNLoad Setup](https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AmigaNLoad-Setup.exe) |
| **Portable (.zip)** | You want to extract the archive and run AmigaNLoad.exe without installing it. | [AmigaNLoad Portable](https://github.com/AmirhoseiNx4/AnyDownload/releases/latest/download/AmigaNLoad-Portable.zip) |

The Portable archive contains only the application executable and its two required image assets. It does not include source code, build folders, test logs, or unrelated utilities.

### Download storage

Downloaded media remains in the folder you choose. Installing or uninstalling the application does not delete your downloaded files.

## Requirements and compatibility

- Windows 10 or Windows 11.
- The published Setup and Portable packages are self-contained Windows executables; Python is not required to run them.
- Supported sites and available formats depend on yt-dlp and may change over time.
- Some sites require a valid login session. Browser-cookie access is available for detected local browser profiles.
- FFmpeg is optional and is not bundled. Some format merging and MP3 conversion operations require a separately installed FFmpeg.
- Use the application only for content you are legally permitted to download.

## Run from source

For development, use Python 3.10 or newer with Tkinter.

~~~powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller
python downloading.py
python -m unittest discover -s tests -v
python build_windows.py
~~~

The build script creates the Setup and Portable packages in the dist folder.

## Privacy and security

AmigaNLoad does not upload your saved download history to a cloud service. The recent-download list is stored locally on your Windows PC.

The published Windows executables are not code-signed. Windows SmartScreen may display a warning. Review the source and release information before running downloaded files; do not disable Windows security protections to bypass a warning.

## Project information

- License: [GPL-3.0-or-later](LICENSE)
- Third-party components: [THIRD_PARTY.md](THIRD_PARTY.md)
- Security guidance: [SECURITY.md](SECURITY.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- Issues and feedback: [GitHub Issues](https://github.com/AmirhoseiNx4/AnyDownload/issues)
- Source repository: [amirhoseinteras/downloading-desktop](https://github.com/AmirhoseiNx4/AnyDownload)
