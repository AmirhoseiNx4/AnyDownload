# Third-party components and notices

AnyDownload is distributed under **GPL-3.0-or-later**. Bundled components retain their own licenses.

## Bundled runtime components

- **FFmpeg 7.1 Essentials build** from Gyan.dev. This build identifies itself as `7.1-essentials_build-www.gyan.dev` and is licensed under **GNU GPL version 3**. The upstream FFmpeg source revision is [`b08d7969c5`](https://github.com/FFmpeg/FFmpeg/commit/b08d7969c5). The upstream Windows build release is [GyanD/codexffmpeg 7.1](https://github.com/GyanD/codexffmpeg/releases/tag/7.1). The corresponding license and build README are included in [`licenses/`](licenses/).
- **yt-dlp 2026.10.21** — [upstream project](https://github.com/yt-dlp/yt-dlp); Unlicense.
- **Pillow 13.0.0** — [upstream project](https://github.com/python-pillow/Pillow); HPND license.
- **pystray 0.19.5** — [upstream project](https://github.com/moses-palmer/pystray); LGPL-3.0.
- **pywin32 312** — [upstream project](https://github.com/mhammond/pywin32); PSF license.
- **certifi 2026.7.22** — [upstream project](https://github.com/certifi/python-certifi); MPL-2.0.
- **PyInstaller 6.22.3** — [upstream project](https://github.com/pyinstaller/pyinstaller); GPLv2-or-later with the bootloader exception. The bootloader is part of the generated executable.

## Build-time installer

- **Inno Setup 7.1.1** — [upstream project and license](https://jrsoftware.org/isinfo.php). It is used only to produce the Setup package. Its current licensing terms distinguish commercial and non-commercial use; obtain the appropriate commercial license if this distribution is used commercially.

## FFmpeg build verification

The release build downloads the upstream `ffmpeg-7.1-essentials_build.7z` archive and verifies its SHA-256 before extraction. It then verifies the extracted `ffmpeg.exe` SHA-256 before bundling it.

- Archive SHA-256: `4D903DA24C1C07EE72E08A38689327AB0593DA9D8802BEAE2FC50868C0C04CFE`
- `ffmpeg.exe` SHA-256: `2CE797A0F88D7F067180338FB227F7B1928EA727BD9A4D7A1D022F7C52AF71A3`

The FFmpeg executable is included in both Windows packages. It is extracted to a temporary runtime directory by the single-file Portable executable and is not installed as a separate file beside the application.
