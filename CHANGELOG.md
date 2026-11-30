# Changelog

## 5.0 — 2026-11-30

- Rebuilt the Windows application as a self-contained, single-file Portable executable.
- Bundled FFmpeg 7.1 so video merging and MP3 conversion work without a separate FFmpeg installation.
- Added a per-user Setup installer with Desktop and Start Menu shortcuts, an uninstaller, and startup launch minimized to the system tray on fresh installs.
- Moved settings to `%APPDATA%\\AnyDownload` and downloads to `%USERPROFILE%\Downloads\AnyDownload`.
- Added migration for older `Data\\Roaming\\AnyDownload` settings and the former `Any Download` folder without overwriting files.
- Standardized MP3 bitrate choices to 128, 192, 256, and 320 kbps, plus original audio.
- Fixed recovered download-progress, completion, quality-estimation, startup-registration, and button-state logic.
- Embedded the application icon and tray image into the executable; no sidecar icon or FFmpeg files are required.

## 3.2 — 2026-11-25

- Previous public release. See the GitHub release history for its packages.
