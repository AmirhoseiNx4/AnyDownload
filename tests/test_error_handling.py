import unittest
from types import SimpleNamespace

import downloading


class ErrorHandlingTests(unittest.TestCase):
    def test_public_only_error_message_is_preserved(self):
        fake = SimpleNamespace()
        error = downloading.PublicOnlyError('Only public videos are supported.')
        self.assertEqual(
            downloading.AnyDownloadApp.format_download_error(fake, error),
            'Only public videos are supported.',
        )

    def test_browser_cookie_error_identifies_selected_browser(self):
        fake = SimpleNamespace(is_login_related_error=lambda text: False)
        message = downloading.AnyDownloadApp.format_download_error(
            fake, RuntimeError('Could not copy Chrome cookie database')
        )
        self.assertIn('selected browser', message.lower())
        self.assertIn('Settings', message)

    def test_youtube_verification_error_explains_public_browser_fallback(self):
        fake = SimpleNamespace(is_login_related_error=lambda text: True)
        message = downloading.AnyDownloadApp.format_download_error(
            fake, RuntimeError('Sign in to confirm you are not a bot')
        )
        self.assertIn('public content', message.lower())
        self.assertIn('YouTube', message)
        self.assertIn('browser', message.lower())

    def test_metadata_options_do_not_use_cookies_by_default(self):
        fake = SimpleNamespace()
        options = downloading.AnyDownloadApp.metadata_options(fake)
        self.assertNotIn('cookiesfrombrowser', options)

    def test_metadata_options_use_only_the_explicitly_selected_browser(self):
        fake = SimpleNamespace()
        options = downloading.AnyDownloadApp.metadata_options(fake, 'chrome')
        self.assertEqual(options['cookiesfrombrowser'], ('chrome',))


if __name__ == '__main__':
    unittest.main(verbosity=2)
