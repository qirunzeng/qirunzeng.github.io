"""Exercise news and project references against the publication catalog."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ContentTests(unittest.TestCase):
    def check_news(self, news, projects=None):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory)
            for relative in ("_data/publications.yml", "_data/projects.yml"):
                target = fixture / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            if projects is not None:
                (fixture / "_data/projects.yml").write_text(json.dumps(projects), encoding="utf-8")
            # JSON is valid YAML, so fixtures need no additional Python dependency.
            (fixture / "index.md").write_text(
                '---\n' + json.dumps({"selected_publications": ["werewolf"]}) + '\n---\n\nIntroduction.\n',
                encoding="utf-8",
            )
            (fixture / "_data/news.yml").write_text(json.dumps([news]), encoding="utf-8")
            return subprocess.run(
                ["ruby", "-r", str(ROOT / "scripts/check_content.rb"),
                 "-e", "ContentChecks.check(ARGV.fetch(0))", str(fixture)],
                text=True, capture_output=True, check=False,
            )

    def test_compact_copy_is_optional(self):
        result = self.check_news({"text": "[WEREWOLF][paper:werewolf]"})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_compact_copy_can_reference_a_known_paper(self):
        result = self.check_news({"text": "Full news", "home_text": "[Paper][paper:werewolf]"})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unknown_compact_reference_is_rejected(self):
        result = self.check_news({"text": "Full news", "home_text": "[Paper][paper:missing-paper]"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown publication reference: missing-paper", result.stderr)

    def test_full_copy_is_still_validated(self):
        result = self.check_news({"text": "[Paper][paper:missing-paper]", "home_text": "Short news"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown publication reference: missing-paper", result.stderr)

    def test_compact_copy_must_be_text(self):
        result = self.check_news({"text": "Full news", "home_text": 42})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("News home_text must be a string", result.stderr)

    def test_unknown_project_paper_is_rejected(self):
        projects = [{"kind": "code", "items": [{"name": "Missing", "paper_id": "missing"}]}]
        result = self.check_news({"text": "News"}, projects)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing paper or venue for project: missing", result.stderr)

    def test_collaborator_repository_stays_off_projects(self):
        projects = [{"kind": "code", "items": [{"name": "WEREWOLF", "paper_id": "werewolf"}]}]
        result = self.check_news({"text": "News"}, projects)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing or external project repository: WEREWOLF", result.stderr)
