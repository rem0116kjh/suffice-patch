"""Verify portable skill installation and link targets, without running project code."""
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
PREFIX = 'suffice-patch/skills/suffice-security/'


class SecurityBundleTests(unittest.TestCase):
    def test_release_files_and_checksums(self):
        result = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'tools/build_release.py'), '--check'],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def setUp(self):
        # Mirror both installed skills, isolated from the source checkout.
        temp = tempfile.TemporaryDirectory(prefix='suffice security ')
        self.addCleanup(temp.cleanup)
        self.skill = Path(temp.name).resolve() / 'suffice-security'
        self.patch = Path(temp.name).resolve() / 'suffice-patch'
        with zipfile.ZipFile(DIST / 'suffice-patch.zip') as bundle:
            for name in bundle.namelist():
                if name.startswith(PREFIX):
                    relative = PurePosixPath(name.removeprefix(PREFIX))
                    base = self.skill
                else:
                    self.assertTrue(name.startswith('suffice-patch/'), name)
                    relative = PurePosixPath(name.removeprefix('suffice-patch/'))
                    base = self.patch
                self.assertFalse(relative.is_absolute() or '..' in relative.parts)
                path = base / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(bundle.read(name))

    def test_fourteen_controls_and_cross_references_resolve_after_install(self):
        entry = self.skill / 'SKILL.md'
        self.assertTrue((self.skill / 'agents/openai.yaml').is_file())
        pending, visited, routes = [entry], set(), set()
        while pending:
            doc = pending.pop()
            if doc in visited:
                continue
            visited.add(doc)
            for link in re.findall(r'\]\(([^)\s]+)\)', doc.read_text(encoding='utf-8')):
                if link.startswith('https://'):
                    continue
                name, _, anchor = link.partition('#')
                target = (doc.parent / name).resolve() if name else doc
                self.assertTrue(target.is_relative_to(self.skill) and target.is_file(), link)
                if anchor:
                    headings = re.findall(r'^## (.+)$', target.read_text(encoding='utf-8'), re.MULTILINE)
                    self.assertIn(anchor, [h.lower().replace(' ', '-') for h in headings], link)
                if doc == entry:
                    routes.add((target, anchor))
                pending.append(target)
        self.assertEqual(len(routes), 14)
        self.assertEqual(visited, set(self.skill.rglob('*.md')))

    def test_selected_guide_fits_exact_read_without_other_topics(self):
        guides = sorted(self.skill.glob('references/*.md'))
        self.assertTrue(guides)
        for guide in guides:
            with self.subTest(guide=guide.name):
                requested = ['SKILL.md', guide.relative_to(self.skill).as_posix()]
                report = json.loads(subprocess.check_output(
                    [sys.executable, '-B', str(self.patch / 'scripts/collect_context.py'),
                     '--exact-files', '--format', 'json', *requested],
                    cwd=self.skill, timeout=15,
                ))
                self.assertEqual([s['path'] for s in report['sources']], requested)
                self.assertEqual(report['git'], {})
                self.assertEqual(report['search'], {})
                for item in report['sources']:
                    self.assertEqual(item['content'], (self.skill / item['path']).read_text(encoding='utf-8'))
