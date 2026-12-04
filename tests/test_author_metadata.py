"""Owner attribution in shipped app and extension metadata."""
import json
import unittest
from pathlib import Path
from zipfile import ZipFile
from core.version import AUTHOR, COPYRIGHT, __version__
from core.i18n import tr, set_language, get_language

ROOT = Path(__file__).resolve().parents[1]


class AuthorMetadataTests(unittest.TestCase):
    def test_owner_and_frozen_version(self):
        self.assertEqual(AUTHOR, 'Rickard Längkvist')
        self.assertEqual(COPYRIGHT, '© 2026 Rickard Längkvist')
        self.assertEqual(__version__, '1.0.0')
        # Release-sidan och README är avsiktligt fria från personuppgifter;
        # copyright finns i LICENSE, i koden (core/version.py) och i
        # donationsdialogen – aldrig på den publika release-sidan.
        self.assertNotIn('Rickard', (ROOT / 'README.md').read_text(encoding='utf-8'))

    def test_about_both_languages(self):
        previous = get_language()
        try:
            for language in ('sv', 'en'):
                set_language(language)
                text = tr('about.text', version=__version__, repo_url='https://github.com/Tokke2/MailOffer')
                self.assertIn('E-postofferten', text)
                self.assertNotIn(AUTHOR, text)
        finally:
            set_language(previous)

    def test_packaged_extension_has_no_personal_data(self):
        with ZipFile(ROOT / 'thunderbird' / 'MailOffer.xpi') as archive:
            manifest = json.loads(archive.read('manifest.json'))
            self.assertEqual(manifest['author'], 'E-postofferten')
            popup = archive.read('popup.html').decode()
            self.assertNotIn('Rickard', popup)
            self.assertNotIn('Längkvist', popup)
