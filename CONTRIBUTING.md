# Contributing to AnyDownload

1. Open a focused issue before proposing substantial changes.
2. Never submit passwords, tokens, browser cookies, private links, or browser-profile data.
3. Install development dependencies with `python -m pip install -r requirements-build.txt`.
4. Run `python -m unittest discover -s tests -v` before submitting a change.
5. On Windows, build both packages with `python build_windows.py`. Set `FFMPEG_PATH` and `INNO_SETUP_COMPILER` when using locally installed build tools.
6. Describe behavior changes and include the tests performed.

Keep pull requests focused and do not add unrelated binaries or generated build output.
