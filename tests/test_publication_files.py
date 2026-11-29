"""Check publication generation without network or Jekyll dependencies."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PublicationFilesTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / '_data').mkdir()
        self.publications = {'conference': [{'id': 'one', 'title': 'First paper'}]}
        self.write_publications()
        self.config = self.root / '_data/citation_sources.json'
        self.config.write_text(json.dumps({'google_author_id': 'google',
                                          'semantic_author_id': 'semantic', 'papers': []}))

    def write_publications(self):
        (self.root / '_data/publications.yml').write_text(json.dumps(self.publications))

    def sync(self, check=False):
        return subprocess.run(
            ['ruby', '-r', str(ROOT / 'scripts/sync_publications.rb'), '-e',
             'PublicationFiles.sync(ARGV.fetch(0), check: ARGV.fetch(1) == "true")',
             str(self.root), str(check).lower()],
            text=True, capture_output=True, check=False,
        )

    def test_generate_add_and_rename_preserves_source_ids(self):
        self.assertEqual(self.sync().returncode, 0)
        self.publications['conference'][0]['title'] = 'Renamed "paper": a study'
        self.publications['preprints'] = [{'id': 'two', 'title': 'New paper'}]
        self.write_publications()
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        config = json.loads(self.config.read_text())
        self.assertEqual(config['google_author_id'], 'google')
        self.assertEqual(config['semantic_author_id'], 'semantic')
        self.assertEqual(config['papers'], self.publications['conference'] + self.publications['preprints'])
        self.assertIn('Renamed', (self.root / 'citations/one.html').read_text())
        page = (self.root / 'citations/two.html').read_text()
        self.assertIn('permalink: "/citations/two/"', page)
        self.assertIn('Citing papers for New paper.', page)

    def test_repeat_sync_preserves_file_timestamps(self):
        self.assertEqual(self.sync().returncode, 0)
        paths = [self.config, self.root / 'citations/one.html']
        before = [path.stat().st_mtime_ns for path in paths]
        self.assertEqual(self.sync().returncode, 0)
        self.assertEqual(before, [path.stat().st_mtime_ns for path in paths])
        self.assertEqual(self.sync(check=True).returncode, 0)

    def test_check_rejects_stale_files_without_writing(self):
        self.assertEqual(self.sync().returncode, 0)
        page = self.root / 'citations/one.html'
        page.write_text('stale')
        result = self.sync(check=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('scripts/sync_publications.rb', result.stderr)
        self.assertEqual(page.read_text(), 'stale')

    def test_invalid_ids_fail_before_any_write(self):
        self.assertEqual(self.sync().returncode, 0)
        original_config = self.config.read_bytes()
        original_page = (self.root / 'citations/one.html').read_bytes()
        for identifier in ('../outside', 'UPPER', ''):
            with self.subTest(identifier=identifier):
                self.publications['conference'].append({'id': identifier, 'title': 'Invalid'})
                self.write_publications()
                self.assertNotEqual(self.sync().returncode, 0)
                self.assertEqual(self.config.read_bytes(), original_config)
                self.assertEqual((self.root / 'citations/one.html').read_bytes(), original_page)
                self.publications['conference'].pop()

    def test_duplicate_ids_fail_before_any_write(self):
        original_config = self.config.read_bytes()
        self.publications['preprints'] = [{'id': 'one', 'title': 'Another paper'}]
        self.write_publications()
        self.assertNotEqual(self.sync().returncode, 0)
        self.assertEqual(self.config.read_bytes(), original_config)
        self.assertFalse((self.root / 'citations').exists())


if __name__ == '__main__':
    unittest.main()
