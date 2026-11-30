import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import downloading


class UserFolderInitializationTests(unittest.TestCase):
    def test_initialize_user_data_creates_settings_and_download_folders(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            appdata = base / 'AppData' / 'Roaming'
            downloads = base / 'UserDownloads'
            with patch.dict(os.environ, {
                'APPDATA': str(appdata),
                'ANYDOWNLOAD_DOWNLOADS_DIR': str(downloads),
            }), patch.object(downloading, 'app_dir', return_value=str(base / 'Install')):
                self.assertEqual(downloading.initialize_user_data(), 0)
                self.assertTrue((appdata / 'AnyDownload').is_dir())
                self.assertTrue((downloads / 'AnyDownload').is_dir())
                self.assertEqual(Path(downloading.settings_path()), appdata / 'AnyDownload' / 'settings.json')

    def test_default_download_folder_is_created_even_when_custom_save_path_is_set(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            appdata = base / 'AppData'
            downloads = base / 'Downloads'
            custom = base / 'CustomMedia'
            appdata.mkdir(parents=True)
            settings = appdata / 'AnyDownload' / 'settings.json'
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({'save_dir': str(custom)}), encoding='utf-8')
            with patch.dict(os.environ, {
                'APPDATA': str(appdata),
                'ANYDOWNLOAD_DOWNLOADS_DIR': str(downloads),
            }), patch.object(downloading, 'settings_path', return_value=str(settings)):
                result = downloading.load_app_settings()
            self.assertEqual(Path(result['save_dir']), custom)
            self.assertTrue((downloads / 'AnyDownload').is_dir())

    def test_old_userprofile_download_path_is_replaced_with_portable_known_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            profile = base / 'UserProfile'
            downloads = profile / 'Downloads'
            legacy = downloads / 'Any Download'
            legacy.mkdir(parents=True)
            (legacy / 'keep.mp4').write_bytes(b'old download')
            settings = base / 'settings.json'
            settings.write_text(json.dumps({
                'save_dir': '%USERPROFILE%\\Downloads\\Any Download'
            }), encoding='utf-8')
            with patch.dict(os.environ, {
                'USERPROFILE': str(profile),
                'APPDATA': str(base / 'AppData'),
                'ANYDOWNLOAD_DOWNLOADS_DIR': str(downloads),
            }), patch.object(downloading, 'settings_path', return_value=str(settings)):
                result = downloading.load_app_settings()
            self.assertEqual(Path(result['save_dir']), downloads / 'AnyDownload')
            self.assertTrue((downloads / 'AnyDownload' / 'keep.mp4').is_file())
            self.assertFalse(legacy.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
