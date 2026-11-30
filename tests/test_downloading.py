import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import downloading


class Value:
    def __init__(self, value=None):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class Button:
    def __init__(self):
        self.options = {}
        self._base_bg = None
        self._hover_bg = None

    def config(self, **kwargs):
        self.options.update(kwargs)


class DownloadingPathTests(unittest.TestCase):
    def test_downloads_root_uses_local_user_profile_downloads(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / 'LocalUser'
            with patch.dict(os.environ, {'USERPROFILE': str(home), 'ANYDOWNLOAD_DOWNLOADS_DIR': ''}), \
                 patch.object(downloading.os.path, 'expanduser', side_effect=lambda value: str(home) if value == '~' else value):
                self.assertEqual(Path(downloading._downloads_root()), home / 'Downloads')
    def test_default_download_dir_migrates_legacy_folders_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'Downloads'
            target = root / 'AnyDownload'
            legacy_space = root / 'Any Download'
            legacy_old = root / 'Downloading'
            target.mkdir(parents=True)
            legacy_space.mkdir()
            legacy_old.mkdir()
            (target / 'same.txt').write_text('current', encoding='utf-8')
            (legacy_space / 'legacy.txt').write_text('from old folder', encoding='utf-8')
            (legacy_old / 'same.txt').write_text('duplicate', encoding='utf-8')
            (legacy_old / 'another.txt').write_text('another', encoding='utf-8')

            with patch.dict(os.environ, {'ANYDOWNLOAD_DOWNLOADS_DIR': str(root)}):
                result = Path(downloading.default_download_dir())

            self.assertEqual(result, target)
            self.assertEqual((target / 'same.txt').read_text(encoding='utf-8'), 'current')
            self.assertEqual((target / 'legacy.txt').read_text(encoding='utf-8'), 'from old folder')
            self.assertEqual((target / 'another.txt').read_text(encoding='utf-8'), 'another')
            self.assertEqual((target / 'same (2).txt').read_text(encoding='utf-8'), 'duplicate')
            self.assertFalse(legacy_space.exists())
            self.assertFalse(legacy_old.exists())

    def test_settings_path_migrates_old_portable_data_to_user_appdata(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            install = base / 'Install'
            legacy_dir = install / 'Data' / 'Roaming' / 'AnyDownload'
            legacy_dir.mkdir(parents=True)
            legacy = legacy_dir / 'settings.json'
            legacy.write_text(json.dumps({'video_quality': '720p', 'audio_quality': '320 kbps'}), encoding='utf-8')
            appdata = base / 'User' / 'AppData' / 'Roaming'

            with patch.dict(os.environ, {'APPDATA': str(appdata)}), patch.object(downloading, 'app_dir', return_value=str(install)):
                result = Path(downloading.settings_path())

            self.assertEqual(result, appdata / 'AnyDownload' / 'settings.json')
            self.assertTrue(result.is_file())
            self.assertEqual(json.loads(result.read_text(encoding='utf-8'))['video_quality'], '720p')
            self.assertFalse((install / 'Data').exists())

    def test_load_app_settings_rewrites_old_download_folder_to_new_name(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'Downloads'
            (root / 'AnyDownload').mkdir(parents=True)
            (root / 'Any Download').mkdir()
            settings = Path(temp) / 'settings.json'
            settings.write_text(json.dumps({'save_dir': '%DOWNLOADS%\\Any Download'}), encoding='utf-8')
            with patch.dict(os.environ, {'ANYDOWNLOAD_DOWNLOADS_DIR': str(root)}), patch.object(downloading, 'settings_path', return_value=str(settings)):
                data = downloading.load_app_settings()
            self.assertEqual(Path(data['save_dir']), root / 'AnyDownload')
            self.assertFalse((root / 'Any Download').exists())

    def test_save_settings_stores_downloads_as_portable_token(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'Downloads'
            folder = root / 'AnyDownload'
            folder.mkdir(parents=True)
            appdata = Path(temp) / 'AppData'
            target = appdata / 'AnyDownload' / 'settings.json'
            fake = SimpleNamespace(
                save_dir=Value(str(folder)),
                start_with_windows_var=Value(False),
                minimize_to_tray_var=Value(True),
                pin_var=Value(False),
                video_quality=Value('720p'),
                audio_quality=Value('320 kbps'),
                youtube_browser_var=Value('chrome'),
            )
            with patch.dict(os.environ, {'APPDATA': str(appdata), 'ANYDOWNLOAD_DOWNLOADS_DIR': str(root)}):
                downloading.AnyDownloadApp.save_settings(fake)
            data = json.loads(target.read_text(encoding='utf-8'))
            self.assertEqual(data['save_dir'], '%DOWNLOADS%\\AnyDownload')
            self.assertEqual(data['video_quality'], '720p')
            self.assertEqual(data['audio_quality'], '320 kbps')
            self.assertEqual(data['youtube_browser'], 'chrome')

    def test_ffmpeg_path_prefers_bundled_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / 'ffmpeg.exe'
            binary.write_bytes(b'ffmpeg-test')
            with patch.object(downloading, 'resource_path', return_value=str(binary)):
                self.assertEqual(downloading.ffmpeg_path(), str(binary))


class DownloadingBehaviorTests(unittest.TestCase):
    def test_audio_quality_choices_are_standard_mp3_bitrates_only(self):
        self.assertEqual(
            downloading.AUDIO_QUALITY_OPTIONS,
            ('320 kbps', '256 kbps', '192 kbps', '128 kbps', 'Original'),
        )
        self.assertNotIn('160 kbps', downloading.AUDIO_QUALITY_OPTIONS)

    def test_audio_quality_build_options_use_selected_standard_bitrate(self):
        for quality in ('128 kbps', '192 kbps', '256 kbps', '320 kbps'):
            with self.subTest(quality=quality):
                fake = SimpleNamespace(
                    save_dir=Value(r'C:\Users\Test\Downloads\AnyDownload'),
                    mode=Value('audio'),
                    quality=Value(quality),
                    progress_hook=lambda status: None,
                    format_selector=lambda: 'bestaudio/best',
                )
                with patch.object(downloading, 'ffmpeg_path', return_value=r'C:\ffmpeg.exe'):
                    options = downloading.AnyDownloadApp.build_options(fake)
                self.assertEqual(
                    options['postprocessors'][0]['preferredquality'],
                    quality.split()[0],
                )

    def test_video_estimate_ignores_formats_without_height(self):
        fake = SimpleNamespace(
            quality=Value('720p'),
            format_bytes=lambda item, duration: item.get('size', 0) if item else 0,
            best_audio_format=lambda formats: {'size': 1000},
        )
        formats = [
            {'height': 1080, 'vcodec': 'h264', 'acodec': 'none', 'size': 10000},
            {'height': 720, 'vcodec': 'h264', 'acodec': 'none', 'size': 6000},
            {'height': None, 'vcodec': 'h264', 'acodec': 'none', 'size': 2000},
            {'height': 480, 'vcodec': 'h264', 'acodec': 'none', 'size': 4000},
        ]
        result = downloading.AnyDownloadApp.video_estimate_bytes(fake, formats, 60)
        self.assertEqual(result, 7000)

    def test_set_download_controls_updates_all_buttons(self):
        fake = SimpleNamespace(download_btn=Button(), pause_btn=Button(), stop_btn=Button())
        downloading.AnyDownloadApp.set_download_controls(fake, active=True, paused=True, stopping=False)
        self.assertEqual(fake.download_btn.options['state'], 'disabled')
        self.assertEqual(fake.pause_btn.options['text'], 'Resume')
        self.assertEqual(fake.pause_btn.options['state'], 'normal')
        self.assertEqual(fake.stop_btn.options['state'], 'normal')
        downloading.AnyDownloadApp.set_download_controls(fake, active=False)
        self.assertEqual(fake.download_btn.options['state'], 'normal')
        self.assertEqual(fake.pause_btn.options['state'], 'disabled')
        self.assertEqual(fake.stop_btn.options['state'], 'disabled')

    def test_progress_hook_handles_unknown_total_and_finalizing_state(self):
        fake = SimpleNamespace(
            active_partial_path='',
            progress_percent_text=Value(''),
            progress=Value(0),
            status=Value(''),
            size_text=Value(''),
            _check_download_control=lambda: None,
            after=lambda delay, callback, *args: callback(*args),
        )
        downloading.AnyDownloadApp.progress_hook(fake, {
            'status': 'downloading', 'downloaded_bytes': 10, 'total_bytes': 0,
            'speed': 1048576, 'eta': 3, 'tmpfilename': 'sample.part',
        })
        self.assertEqual(fake.progress_percent_text.get(), '—')
        self.assertEqual(fake.progress.get(), 0)
        self.assertEqual(fake.active_partial_path, 'sample.part')
        self.assertIn('Downloading', fake.status.get())
        self.assertIn('1.0 MB/s', fake.status.get())

        downloading.AnyDownloadApp.progress_hook(fake, {'status': 'finished'})
        self.assertEqual(fake.progress.get(), 100)
        self.assertEqual(fake.progress_percent_text.get(), '100%')
        self.assertEqual(fake.status.get(), 'Finalizing file…')

    def _worker_fake(self, attempt):
        events = []
        fake = SimpleNamespace(
            progress=Value(0),
            progress_percent_text=Value(''),
            status=Value(''),
            size_text=Value(''),
            active_partial_path='',
            stop_event=threading.Event(),
            after=lambda delay, callback, *args: callback(*args),
            _check_download_control=lambda: None,
            attempt_download=attempt,
            is_youtube_url=lambda url: False,
            is_login_related_error=lambda exc: False,
            cleanup_partial_file=lambda: events.append(('cleanup',)),
            fetch_public_youtube_info=lambda url, browser: {'availability': 'public'},
            set_status_badge=lambda value: events.append(('badge', value)),
            set_status_icon=lambda value: events.append(('icon', value)),
            finish_download_ui=lambda: events.append(('finish',)),
            _record_cancelled=lambda: events.append(('cancelled',)),
            format_download_error=lambda exc: str(exc),
        )
        fake.events = events
        return fake

    def test_download_worker_marks_success_done_after_download(self):
        fake = self._worker_fake(lambda url, browser=None: {'filesize': 2048})
        downloading.AnyDownloadApp.download_worker(fake, 'https://example.test/video')
        self.assertEqual(fake.progress.get(), 100)
        self.assertEqual(fake.progress_percent_text.get(), 'Done')
        self.assertEqual(fake.status.get(), 'Downloaded successfully')
        self.assertIn(('badge', 'COMPLETE'), fake.events)
        self.assertIn(('icon', 'ok'), fake.events)
        self.assertIn(('finish',), fake.events)

    def test_download_worker_completes_after_public_browser_fallback(self):
        calls = []
        def attempt(url, browser=None):
            calls.append((url, browser))
            if len(calls) == 1:
                raise RuntimeError('Sign in to confirm you are not a bot')
            return {'filesize': 1024, 'availability': 'public', 'is_private': False, 'is_unlisted': False}
        fake = self._worker_fake(attempt)
        fake.is_youtube_url = lambda url: True
        fake.is_login_related_error = lambda exc: 'Sign in' in str(exc)
        downloading.AnyDownloadApp.download_worker(fake, 'https://youtube.com/watch?v=test', 'chrome')
        self.assertEqual(calls, [('https://youtube.com/watch?v=test', None), ('https://youtube.com/watch?v=test', 'chrome')])
        self.assertEqual(fake.progress_percent_text.get(), 'Done')
        self.assertEqual(fake.status.get(), 'Downloaded successfully')
        self.assertIn(('badge', 'COMPLETE'), fake.events)
        self.assertIn(('finish',), fake.events)

    def test_apply_startup_setting_uses_current_executable_and_tray_flag(self):
        fake = SimpleNamespace(start_with_windows_var=Value(True), minimize_to_tray_var=Value(True))
        set_value = Mock()
        with patch.object(downloading.winreg, 'CreateKey', return_value='fake-key'), \
             patch.object(downloading.winreg, 'DeleteValue', side_effect=FileNotFoundError), \
             patch.object(downloading.winreg, 'SetValueEx', set_value), \
             patch.object(downloading.winreg, 'CloseKey'), \
             patch.object(downloading.sys, 'frozen', True, create=True), \
             patch.object(downloading.sys, 'executable', r'C:\Apps\AnyDownload\AnyDownload.exe'):
            downloading.AnyDownloadApp.apply_startup_setting(fake)
        args = set_value.call_args.args
        self.assertEqual(args[1], 'AnyDownload')
        self.assertEqual(args[4], r'"C:\Apps\AnyDownload\AnyDownload.exe" --tray')


if __name__ == '__main__':
    unittest.main(verbosity=2)
