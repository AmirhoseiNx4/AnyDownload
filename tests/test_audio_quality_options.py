import unittest
import downloading


class AudioQualityOptionsTests(unittest.TestCase):
    def test_mp3_quality_options_are_standard_bitrates(self):
        self.assertEqual(
            downloading.AUDIO_QUALITY_OPTIONS,
            ('320 kbps', '256 kbps', '192 kbps', '128 kbps', 'Original'),
        )
        self.assertNotIn('160 kbps', downloading.AUDIO_QUALITY_OPTIONS)


if __name__ == '__main__':
    unittest.main(verbosity=2)
