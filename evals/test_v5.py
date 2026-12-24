"""Observable v5 CLI, change selection, bounded output and read-only checks."""
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/collect_context.py'


class RepositoryCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='suffice-v5-')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / 'repo'
        self.root.mkdir()
        self.git('init', '-q')
        self.write('AGENTS.md', 'Preserve user work.\n')

    def git(self, *args):
        return subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', *args], cwd=self.root,
                              check=True, capture_output=True)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def commit(self):
        self.git('add', '.')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@invalid.local',
                 'commit', '-qm', 'fixture')

    def run_cli(self, *args, root=None):
        return subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(root or self.root),
                               *args], capture_output=True, text=True, timeout=15)

    def report(self, *args, root=None):
        result = self.run_cli(*args, '--format', 'json', root=root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        return json.loads(result.stdout)


class V5Tests(RepositoryCase):
    def test_version_and_invalid_combinations(self):
        # Compare against the installed skill, including when testing an older ZIP.
        skill = (SCRIPT.parents[1] / 'SKILL.md').read_text(encoding='utf-8')
        version = re.search(r'^  version: "(\d+\.\d+\.\d+)"$', skill, re.MULTILINE)
        self.assertIsNotNone(version)
        self.assertEqual(self.run_cli('--version').stdout.strip(), 'SufficePatch ' + version[1])
        for args in [(), ('--include-untracked', 'AGENTS.md'),
                     ('--changed', 'staged', '--include-untracked'),
                     ('AGENTS.md', '--max-bytes', str(1 << 80))]:
            self.assertEqual(self.run_cli(*args).returncode, 2)

    def test_missing_filename_does_not_select_a_python_file_with_the_same_stem(self):
        self.write('app/cost.py', 'def total(): return 100\n')
        self.write('cost.py', 'def total(): return 200\n')
        for name in ('app/cost.ts', 'cost.js', 'app/cost.missing'):
            with self.subTest(name=name):
                result = self.run_cli(name)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
        self.assertEqual(self.report('app.cost.total')['sources'][0]['path'], 'app/cost.py')

    def test_reference_search_respects_ignored_files(self):
        self.write('.gitignore', 'app/local.py\n')
        self.write('.ignore', 'app/extra.py\n')
        self.write('app/cost.py', 'def compute_total(): return 5\n')
        for caller in ('test_cost', 'local', 'extra'):
            self.write('app/' + caller + '.py', 'compute_total()\n')
        report = self.report('app/cost.py', '--scope', 'app')
        self.assertEqual({s['path'] for s in report['sources']},
                         {'AGENTS.md', 'app/cost.py', 'app/test_cost.py'})
        self.assertEqual(self.report('app/local.py')['sources'][0]['path'], 'app/local.py')

    def test_code_references_precede_documents_and_data(self):
        self.write('zeta/rates.py', 'def shipping_rate(): return 3\n')
        self.write('zeta/checkout.py', 'from zeta.rates import shipping_rate\n')
        self.write('README.md', 'shipping_rate\n' + 'x' * 3000)
        self.write('data.json', '{"shipping_rate": 1}\n')
        report = self.report('zeta/rates.py', '--max-bytes', '3200')
        paths = [item['path'] for item in report['sources']]
        self.assertIn('zeta/checkout.py', paths)
        self.assertFalse({'README.md', 'data.json'}.intersection(paths))
        notice = next(n for n in report['notices'] if 'not loaded' in n)
        self.assertIn('README.md', notice)
        self.assertIn('data.json', notice)
        # A document target still loads the documents that mention it.
        self.write('guide.md', 'Shipping guide\n')
        self.write('links.md', 'See guide.md\n')
        self.assertIn('links.md', [item['path'] for item in self.report('guide.md')['sources']])

    def test_code_reference_survives_candidate_limit(self):
        self.write('src/rates.py', 'def shipping_rate(): return 3\n')
        for index in range(12):
            self.write(f'docs/{index:02}.md', 'shipping_rate\n')
        self.write('other/caller.js', 'shipping_rate()\n')
        self.write('src/caller.py', 'shipping_rate()\n')
        self.write('tests/test_rates.py', 'shipping_rate()\n')
        report = self.report('src/rates.py', '--max-search-matches', '3')
        paths = [item['path'] for item in report['sources'] if 'textual match' in item['reason']]
        self.assertEqual(paths, ['tests/test_rates.py', 'src/caller.py'])
        self.assertTrue(any('limit reached' in n for n in report['notices']))

    def test_document_notice_excludes_imports_of_matched_code(self):
        self.write('rates.js', 'export function calcRate() {}\n')
        self.write('checkout.js', 'import "./data.json"; calcRate();\n')
        self.write('data.json', '{"name":"calcRate"}\n')
        self.write('guide.md', 'calcRate\n')
        self.write('links.md', 'See guide.md\n')
        self.write('instructions.md', 'Check calcRate\n')
        (self.root / 'AGENTS.md').unlink()
        (self.root / 'AGENTS.md').symlink_to('instructions.md')
        report = self.report('rates.js', 'guide.md')
        paths = {item['path']: item['reason'] for item in report['sources']}
        self.assertEqual(paths['data.json'], 'local import')
        self.assertEqual(paths['guide.md'], 'requested target')
        self.assertEqual(paths['instructions.md'], 'project instructions')
        self.assertNotIn('links.md', paths)
        notice = next(n for n in report['notices'] if 'not loaded' in n)
        self.assertIn('1 document/configuration', notice)
        self.assertIn('links.md', notice)
        self.assertNotIn('data.json', notice)
        self.assertEqual(report['search']['matching_files'], 6)

    def test_document_notice_shows_complete_paths_within_its_limit(self):
        self.write('rates.py', 'def calc_rate(): pass\n')
        names = ['guide/' + 'g' * 100 + str(i) + '.md' for i in range(6)]
        for name in names:
            self.write(name, 'calc_rate\n')
        notice = next(n for n in self.report('rates.py')['notices'] if 'not loaded' in n)
        shown = sum(name in notice for name in names)
        self.assertGreater(shown, 0)
        self.assertEqual(notice.count('guide/'), shown)
        self.assertIn(f'and {6 - shown} more', notice)
        self.assertLessEqual(len(notice), 500)

    def test_deeply_nested_python_does_not_stop_collection(self):
        # This reaches the parser's MemoryError path on CPython 3.12. Python 3.9 parses it.
        source = 'not ' * 9999 + 'True'
        self.write('nested.py', source)
        report = self.report('nested.py')
        self.assertEqual(report['sources'][0]['path'], 'nested.py')
        try:
            ast.parse(source)
        except (MemoryError, RecursionError, SyntaxError):
            self.assertTrue(any('Python AST unavailable' in n for n in report['notices']))

    def test_missing_object_does_not_run_a_configured_remote_command(self):
        self.write('app.py', 'value = 1\n')
        self.commit()
        marker = self.base / 'ran'
        helper = self.base / 'helper.sh'
        helper.write_text(f'#!/bin/sh\ntouch {shlex.quote(str(marker))}\nexit 1\n', encoding='utf-8')
        helper.chmod(0o755)
        blob = self.git('rev-parse', 'HEAD:app.py').stdout.decode().strip()
        (self.root / '.git/objects' / blob[:2] / blob[2:]).unlink()
        for key, value in (('core.repositoryformatversion', '1'), ('extensions.partialClone', 'origin'),
                           ('remote.origin.url', str(self.base)), ('remote.origin.promisor', 'true'),
                           ('remote.origin.uploadpack', str(helper)), ('protocol.allow', 'always')):
            self.git('config', key, value)
        self.write('app.py', 'value = 2\n')
        report = self.report('app.py')
        self.assertFalse(marker.exists())
        self.assertEqual(report['sources'][0]['path'], 'app.py')
        self.assertTrue(any('GIT DIFF unavailable' in n for n in report['notices']))

    def test_newline_in_target_name_keeps_other_symbol_searches(self):
        name = 'rates\nlocal.py'
        self.write(name, 'def calc_rate(): pass\n')
        self.write('checkout.py', 'calc_rate()\n')
        report = self.report(name)
        self.assertIn('checkout.py', [s['path'] for s in report['sources']])
        self.assertTrue(any('symbol' in n.lower() and 'omitted' in n for n in report['notices']))

    def test_dash_directory_is_literal_in_maps_and_reference_scopes(self):
        self.write('rates.py', 'def calc_rate(): pass\n')
        self.write('-/checkout.py', 'calc_rate()\n')
        self.assertEqual(self.report('--paths-only', './-')['file_map'], ['-/checkout.py'])
        report = self.report('rates.py', '--scope', '-')
        self.assertIn('-/checkout.py', [s['path'] for s in report['sources']])

    def test_uppercase_cpp_extension_in_reference_search(self):
        self.write('rates.C', 'int calc_rate() { return 3; }\n')
        self.write('checkout.C', 'int checkout() { return calc_rate(); }\n')
        report = self.report('rates.C', '--symbol', 'calc_rate')
        self.assertIn('checkout.C', [s['path'] for s in report['sources']])

    def test_unavailable_reference_search_is_not_zero_matches(self):
        self.write('rates.py', 'def calc_rate(): pass\n')
        args = ('rates.py', '--symbol', 'NoReferences')
        self.assertEqual(self.report(*args)['search']['matching_files'], 0)
        with mock.patch.dict(os.environ, {'PATH': str(self.base)}):
            report = self.report(*args)
        self.assertNotIn('matching_files', report['search'])
        self.assertTrue(any('Caller/test search unavailable' in n for n in report['notices']))

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'requires named pipes')
    def test_non_regular_target_does_not_silently_load_unrelated_context(self):
        os.mkfifo(self.root / 'channel.py')
        result = self.run_cli('channel.py')
        self.assertEqual(result.returncode, 2)
        self.assertIn('regular file', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_long_text_paths_indicate_truncation_and_json_keeps_the_path(self):
        name = ('d' * 90 + '/') * 6 + 'file.md'
        self.write(name, 'fixture\n')
        self.assertIn(name, self.report('--paths-only', '.')['file_map'])
        self.assertIn('truncated', self.run_cli('--paths-only', '.').stdout)
        notices = self.report('--exact-files', name, '--max-bytes', '1')['notices']
        self.assertTrue(any(n.endswith('[truncated]') and len(n) <= 500 for n in notices))

    def test_import_hint_limit_is_reported_for_each_capped_list(self):
        self.write('dep.py', '')
        self.write('dep.h', '')
        self.write('src/dep.rs', '')
        for name, source in [
            ('service.py', 'import ' + ','.join(['dep'] * 97)),
            ('service.py', 'from . import ' + ','.join(['dep'] * 97)),
            ('service.c', '#include "dep.h"\n' * 97),
            ('src/lib.rs', 'mod dep;\n' * 97),
            ('src/lib.rs', 'use crate::dep;\n' * 97),
        ]:
            with self.subTest(name=name, source=source[:12]):
                self.write(name, source)
                report = self.report(name, '--symbol', 'NoReferences')
                self.assertTrue(any('Import reference limit' in n for n in report['notices']))

    def test_text_symbol_limit_is_reported_before_caller_search(self):
        for name, template in [('main.js', 'function item{}() {{}}'), ('main.c', 'int item{}() {{return 1;}}'),
                               ('main.dart', 'int item{}() => 1;')]:
            with self.subTest(name=name):
                self.write(name, '\n'.join(template.format(i) for i in range(33)))
                self.assertTrue(any('Symbol hint limit' in n for n in self.report(name)['notices']))

    def test_rust_module_depth_limit_is_reported(self):
        self.write('src/lib.rs', 'use crate::' + 'part::' * 12 + 'leaf;\n')
        self.write('src/part.rs', '')
        leaf = 'src/' + 'part/' * 12 + 'leaf.rs'
        self.write(leaf, '')
        report = self.report('src/lib.rs', '--symbol', 'NoReferences')
        self.assertNotIn(leaf, [s['path'] for s in report['sources']])
        self.assertTrue(any('Rust module depth limit' in n for n in report['notices']))

    def test_manifest_ancestor_limit_is_reported(self):
        name = 'pkg/' * 12 + 'service.py'
        self.write(name, 'value = 3\n')
        self.write('pyproject.toml', '[project]\n')
        report = self.report(name)
        self.assertNotIn('pyproject.toml', [s['path'] for s in report['sources']])
        self.assertTrue(any('ancestor limit' in n for n in report['notices']))

    def test_manifest_candidate_limit_is_reported(self):
        for depth in range(5):
            for name in ('pyproject.toml', 'setup.py', 'setup.cfg', 'tox.ini', 'requirements.txt'):
                self.write('pkg/' * depth + name, '')
        name = 'pkg/' * 4 + 'service.py'
        self.write(name, 'value = 3\n')
        report = self.report(name, '--max-files', '40')
        self.assertEqual(sum('manifest' in s['reason'] for s in report['sources']), 24)
        self.assertTrue(any('Manifest candidate limit' in n for n in report['notices']))

    def test_exact_byte_limit_is_reported_as_bytes(self):
        self.write('AGENTS.md', 'a')
        report = self.report('AGENTS.md', '--max-bytes', '1')
        self.assertEqual(report['source_bytes'], 1)
        self.assertTrue(any('Byte limit' in n and 'search skipped' in n for n in report['notices']))

    def test_large_valid_budget_on_a_small_file(self):
        result = self.report('AGENTS.md', '--max-bytes', str(sys.maxsize - 1))
        self.assertEqual(result['sources'][0]['content'], 'Preserve user work.\n')

    def test_overlong_file_or_scope_returns_a_cli_error(self):
        too_long = 'x' * 300 + '.py'
        for args in [(too_long,), ('--exact-files', too_long), ('AGENTS.md', '--scope', too_long)]:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn('Traceback', result.stderr)

    def test_json_contents_hashes_and_summary_equivalence(self):
        self.write('quote.py', 'def quote():\n    return "한글"\n' + '# body sentinel\n' * 300)
        self.commit()
        self.write('quote.py', (self.root / 'quote.py').read_text() + '# DIFF_SENTINEL\n')
        full = self.report('quote.py')
        short = self.report('quote.py', '--summary')
        self.assertEqual(full['schema_version'], 1)
        self.assertEqual(full['source_count'], len(full['sources']))
        self.assertEqual(full['source_bytes'], sum(s['bytes'] for s in full['sources']))
        for source in full['sources']:
            raw = (self.root / source['path']).read_bytes()
            self.assertEqual(source['content'].encode(), raw)
            self.assertEqual(source['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual([{k: v for k, v in s.items() if k != 'content'} for s in full['sources']], short['sources'])
        self.assertEqual(set(short['git']), {'GIT STATUS'})
        self.assertNotIn('body sentinel', json.dumps(short))
        self.assertNotIn('DIFF_SENTINEL', json.dumps(short))
        self.assertLess(len(json.dumps(short)), len(json.dumps(full)) / 2)

    def test_changed_modes_and_current_worktree_source(self):
        for name in ('first.txt', 'second.txt', 'third.txt'):
            self.write(name, 'initial\n')
        self.commit()
        self.write('first.txt', 'staged version\n')
        self.git('add', 'first.txt')
        self.write('first.txt', 'current unstaged version\n')
        self.write('second.txt', 'worktree only\n')
        self.write('new.txt', 'untracked sentinel\n')
        staged = self.report('--changed', 'staged')
        worktree = self.report('--changed', 'worktree')
        both = self.report('--changed', 'all')
        self.assertEqual([c['path'] for c in staged['changes']], ['first.txt'])
        self.assertEqual({c['path'] for c in worktree['changes']}, {'first.txt', 'second.txt'})
        self.assertEqual(both['changes'], worktree['changes'])
        first = next(s for s in staged['sources'] if s['path'] == 'first.txt')
        self.assertEqual(first['content'], 'current unstaged version\n')
        self.assertIn('+staged version', staged['git']['GIT STAGED DIFF']['output'])
        self.assertNotIn('untracked sentinel', json.dumps(both))
        all_files = self.report('--changed', 'all', '--include-untracked')
        self.assertIn('new.txt', [c['path'] for c in all_files['changes']])

    def test_clean_repository_has_no_fallback(self):
        self.write('private.txt', 'SHOULD_NOT_LOAD\n')
        self.commit()
        report = self.report('--changed', 'all')
        self.assertEqual(report['changes'], [])
        self.assertEqual(report['sources'], [])
        self.assertEqual(report['git'], {})
        self.assertNotIn('SHOULD_NOT_LOAD', json.dumps(report))

    def test_scopes_and_nested_root(self):
        for name in ('apps/a/item.txt', 'apps/b/item.txt'):
            self.write(name, 'initial\n')
        self.commit()
        self.write('apps/a/item.txt', 'in scope\n')
        self.write('apps/b/item.txt', 'OUTSIDE_SCOPE_SENTINEL\n')
        report = self.report('--changed', 'all', '--scope', 'apps/a')
        self.assertEqual([c['path'] for c in report['changes']], ['apps/a/item.txt'])
        self.assertNotIn('OUTSIDE_SCOPE_SENTINEL', json.dumps(report))
        nested = self.report('--changed', 'all', root=self.root / 'apps/a')
        self.assertEqual([c['path'] for c in nested['changes']], ['item.txt'])
        self.assertIn('item.txt', [s['path'] for s in nested['sources']])

    def test_deleted_source_keeps_diff_and_references(self):
        self.write('removed.py', 'def removed():\n    return 7\n')
        self.write('consumer.py', 'from removed import removed\n')
        self.commit()
        (self.root / 'removed.py').unlink()
        report = self.report('--changed', 'all')
        self.assertEqual(report['changes'][0]['path'], 'removed.py')
        self.assertIn('consumer.py', [s['path'] for s in report['sources']])
        self.assertNotIn('removed.py', [s['path'] for s in report['sources']])
        self.assertIn('-def removed():', report['git']['GIT DIFF']['output'])

    def test_rename_with_spaces_unicode_and_newline(self):
        old, new = 'old file.txt', '새 파일\nrenamed.txt'
        self.write(old, 'rename content\n')
        self.commit()
        self.git('mv', old, new)
        report = self.report('--changed', 'staged')
        self.assertEqual(report['changes'], [{'path': new, 'original_path': old, 'status': 'R '}])
        self.assertIn(new, [s['path'] for s in report['sources']])
        self.assertIn('rename from', report['git']['GIT STAGED DIFF']['output'])

    def test_recreated_deleted_and_renamed_paths_need_separate_selection(self):
        self.write('removed.py', 'old_value = 1\n')
        self.write('before.py', 'def calc_rate(): pass\n')
        self.write('caller.py', 'from before import calc_rate\nimport removed\n')
        self.commit()
        self.git('rm', '-q', 'removed.py')
        self.git('mv', 'before.py', 'after.py')
        old = {'before.py', 'removed.py'}
        for name in old:
            self.write(name, '# calc_rate\nREPLACEMENT = True\n')
        staged = self.report('--changed', 'staged')
        self.assertEqual({s['path'] for s in staged['sources']}, {'after.py', 'AGENTS.md', 'caller.py'})
        self.assertIn('-old_value', staged['git']['GIT STAGED DIFF']['output'])
        self.assertIn('rename from before.py', staged['git']['GIT STAGED DIFF']['output'])
        for args in [('--changed', 'all', '--include-untracked'), ('before.py', 'removed.py', '--changed', 'staged')]:
            self.assertTrue(old.issubset(s['path'] for s in self.report(*args)['sources']))

    def test_unborn_branch_and_explicit_targets(self):
        self.write('new.py', 'VALUE = 7\n')
        self.git('add', 'new.py')
        report = self.report('AGENTS.md', '--changed', 'staged')
        self.assertEqual(report['changes'][0]['status'], 'A ')
        self.assertEqual({s['path'] for s in report['sources']}, {'new.py', 'AGENTS.md'})

    def test_symlink_outside_root_never_read(self):
        outside = self.base / 'outside.txt'
        outside.write_text('OUTSIDE_BODY_SENTINEL\n')
        (self.root / 'escape.txt').symlink_to(outside)
        self.git('add', 'escape.txt')
        report = self.report('--changed', 'all')
        self.assertEqual(report['changes'], [])
        self.assertNotIn('OUTSIDE_BODY_SENTINEL', json.dumps(report))

    def test_changed_limits_and_json_directory_map(self):
        for index in range(8):
            self.write(f'files/{index}.txt', str(index) * 200)
        self.git('add', '.')
        report = self.report('--changed', 'staged', '--max-search-matches', '3', '--max-files', '2')
        self.assertEqual(len(report['changes']), 3)
        self.assertLessEqual(len(report['sources']), 2)
        self.assertTrue(any('limit' in n.lower() for n in report['notices']))
        mapped = self.report('files', '--max-search-matches', '2')
        self.assertEqual(len(mapped['file_map']), 2)
        self.assertEqual(mapped['sources'], [])

    def test_capped_file_map_is_repeatable_and_sorted(self):
        for index in reversed(range(40)):
            self.write(f'files/item_{index:02d}.txt', 'example\n')
        maps = [self.report('files', '--max-search-matches', '3')['file_map'] for _ in range(3)]
        self.assertEqual(maps, [['files/item_00.txt', 'files/item_01.txt', 'files/item_02.txt']] * 3)

    def test_directory_map_intersects_target_and_scope_before_limiting(self):
        price = 'cart/src/price.ts'
        self.write(price, 'export const price = 3;\n')
        self.write('cart/docs/setup.md', 'Setup\n')
        self.write('search/query.ts', 'export const query = "";\n')
        for target, scope, expected in [
            ('cart/src', 'cart', [price]),
            ('cart', 'cart/src', [price]),
            ('cart/src', 'search', []),
        ]:
            with self.subTest(target=target, scope=scope):
                result = self.report(target, '--scope', scope, '--max-search-matches', '1')
                self.assertEqual(result['file_map'], expected)
                self.assertEqual(result['sources'], [])

    def test_directory_map_with_multiple_targets_and_scopes(self):
        expected = ['apps/cart/docs/setup.md', 'apps/cart/src/main.py', 'tools/checks/lint.py']
        for name in [*expected, 'apps/search/api.py', 'tools/notes.md']:
            self.write(name, '# fixture\n')
        result = self.report('tools', 'apps/cart/src', 'apps/cart', 'AGENTS.md',
                             '--scope', 'tools/checks', '--scope', 'apps/cart/src', '--scope', 'apps')
        self.assertEqual(result['file_map'], expected)
        self.assertIn('AGENTS.md', [source['path'] for source in result['sources']])

    def test_no_git_is_an_error_for_change_selection_only(self):
        plain = self.base / 'plain'
        plain.mkdir()
        (plain / 'file.txt').write_text('readable\n')
        self.assertEqual(self.run_cli('--changed', 'all', root=plain).returncode, 2)
        self.assertEqual(self.report('file.txt', root=plain)['sources'][0]['content'], 'readable\n')

    def test_change_selection_disables_filters_and_preserves_index(self):
        self.write('file.py', 'VALUE = 1\n')
        self.write('.gitattributes', '*.py filter=probe diff=probe\n')
        self.commit()
        self.write('file.py', 'VALUE = 2\n')
        marker = self.base / 'executed'
        helper = self.base / 'helper.sh'
        helper.write_text('#!/bin/sh\ntouch ' + shlex.quote(str(marker)) + '\ncat\n')
        helper.chmod(0o700)
        for name in ('filter.probe.clean', 'filter.probe.process', 'diff.probe.textconv',
                     'diff.external', 'core.fsmonitor'):
            self.git('config', name, str(helper))
        before = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        report = self.report('--changed', 'all')
        after = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        self.assertFalse(marker.exists())
        self.assertIn('file.py', [c['path'] for c in report['changes']])

    def test_cache_is_fresh_between_invocations(self):
        self.write('go.mod', 'module example.test/one\n')
        self.write('main.go', 'package main\nimport "example.test/one/shared"\n')
        self.write('shared/value.go', 'package shared\nconst Value = 1\n')
        first = self.report('main.go')
        self.write('shared/value.go', 'package shared\nconst Value = 9\n')
        second = self.report('main.go')
        body = lambda r: next(s['content'] for s in r['sources'] if s['path'] == 'shared/value.go')
        self.assertIn('Value = 1', body(first))
        self.assertIn('Value = 9', body(second))

    def test_shared_package_manifest_is_not_reread_for_every_source(self):
        self.write('go.mod', 'module example.test/one\n')
        for index in range(10):
            self.write(f'pkg/file{index}.go', f'package pkg\nfunc Value{index}() int {{ return {index} }}\n')
        reads = []
        original = Path.open

        def counted(path, mode='r', *args, **kwargs):
            if mode == 'rb' and path == self.root / 'go.mod':
                reads.append(path)
            return original(path, mode, *args, **kwargs)

        output = io.StringIO()
        with mock.patch.object(Path, 'open', counted), redirect_stdout(output), mock.patch.object(
                sys, 'argv', [str(SCRIPT), '--root', str(self.root), 'pkg/file0.go', '--format', 'json']):
            runpy.run_path(str(SCRIPT), run_name='__main__')
        report = json.loads(output.getvalue())
        self.assertEqual(len([s for s in report['sources'] if s['path'].endswith('.go')]), 10)
        self.assertLessEqual(len(reads), 2, 'Manifest should be read for source output and once for import hints')


class PrivacyModeTests(RepositoryCase):
    def test_inventory_does_not_open_sources_or_invoke_content_tools(self):
        self.write('app/main.py', 'import helpers\n')
        self.write('app/helpers.py', 'PRIVATE_FIXTURE = True\n')
        self.write('app/pyproject.toml', '[project]\n')
        original_open, original_popen = Path.open, subprocess.Popen
        commands, opened = [], []

        def record_open(path, *args, **kwargs):
            if path.is_relative_to(self.root):
                opened.append(str(path))
            return original_open(path, *args, **kwargs)

        def record_command(command, *args, **kwargs):
            commands.append(command)
            return original_popen(command, *args, **kwargs)

        output = io.StringIO()
        command = [str(SCRIPT), '--root', str(self.root), '--paths-only', '--format', 'json',
                   'app/main.py', '.', '--scope', 'app']
        with mock.patch.object(Path, 'open', record_open), mock.patch.object(subprocess, 'Popen', record_command), \
                mock.patch.object(sys, 'argv', command), redirect_stdout(output):
            runpy.run_path(str(SCRIPT), run_name='__main__')
        report = json.loads(output.getvalue())
        self.assertEqual(opened, [])
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0][0], 'rg')
        self.assertIn('--files', commands[0])
        self.assertEqual(report['file_map'], ['app/main.py', 'app/helpers.py', 'app/pyproject.toml'])
        self.assertEqual(report['mode'], 'paths-only')
        self.assertEqual(report['sources'], [])
        self.assertEqual(report['source_bytes'], 0)
        self.assertEqual(report['source_count'], 0)
        self.assertEqual(report['search'], {})
        self.assertEqual(report['git'], {})
        self.assertNotIn(str(self.root), output.getvalue())

    def test_inventory_scopes_changes_without_status_hashes_bodies_or_diffs(self):
        old = 'OLD_VALUE\n'
        new = 'NEW_VALUE\n'
        self.write('app/.env', old)
        self.write('app/gone.txt', old)
        self.write('other/notes.txt', old)
        self.commit()
        self.write('app/.env', new)
        (self.root / 'app/gone.txt').unlink()
        self.write('other/notes.txt', new)
        self.write('app/draft.txt', new)
        args = ('--paths-only', '--changed', 'all', '--include-untracked', '--scope', 'app')
        report = self.report(*args)
        self.assertEqual({c['path'] for c in report['changes']}, {'app/.env', 'app/gone.txt', 'app/draft.txt'})
        self.assertEqual(report['file_map'], [])
        self.assertEqual(report['git'], {})
        self.assertEqual(report['sources'], [])
        text = self.run_cli(*args).stdout
        self.assertIn('app/gone.txt', text)
        for private in (str(self.root), 'other/notes.txt', 'OLD_VALUE', 'NEW_VALUE',
                        hashlib.sha256(new.encode()).hexdigest()):
            self.assertNotIn(private, text + json.dumps(report))

    def test_inventory_rename_and_limit(self):
        self.write('before.txt', 'unchanged\n')
        self.commit()
        self.git('mv', 'before.txt', 'new name\nnext.txt')
        report = self.report('--paths-only', '--changed', 'staged')
        self.assertEqual(report['changes'][0]['original_path'], 'before.txt')
        self.assertEqual(report['changes'][0]['path'], 'new name\nnext.txt')
        self.assertIn('before.txt', self.run_cli('--paths-only', '--changed', 'staged').stdout)
        args = ('--paths-only', 'new name\nnext.txt', '.', '--max-search-matches', '1')
        self.assertEqual(self.report(*args)['file_map'], ['new name\nnext.txt'])
        text = self.run_cli(*args).stdout
        self.assertNotIn('new name\nnext.txt', text)
        self.assertNotIn('--symbol', text)

    def test_exact_files_omits_every_implicit_source_and_git(self):
        self.write('src/item.py', 'OLD_ITEM = 0\n')
        self.write('src/names.py', 'PRIVATE_NAME = 1\n')
        self.write('src/test_item.py', 'from item import price\n')
        self.write('src/pyproject.toml', '[project]\n')
        self.commit()
        current = 'from names import price\n'
        self.write('src/item.py', current)
        args = ('--exact-files', 'src/item.py', 'src/item.py', '--scope', 'src')
        full = self.report(*args)
        self.assertEqual(full['mode'], 'exact-files')
        self.assertEqual([s['path'] for s in full['sources']], ['src/item.py'])
        self.assertEqual(full['sources'][0]['content'], current)
        self.assertEqual(full['git'], {})
        self.assertEqual(full['search'], {})
        self.assertNotIn('OLD_ITEM', json.dumps(full))
        self.assertNotIn(str(self.root), json.dumps(full))
        short = self.report(*args, '--summary')
        self.assertNotIn('content', short['sources'][0])
        self.assertEqual(short['sources'][0]['sha256'], hashlib.sha256(current.encode()).hexdigest())
        self.assertEqual(self.report(*args, '--max-bytes', '3')['sources'], [])

    def test_limited_modes_reject_ambiguous_input_before_emitting_any_source(self):
        main = self.write('src/main.py', 'SECRET_FIXTURE = 7\n')
        (self.root / 'alias.py').symlink_to(main)
        for extra in [('--paths-only', '--exact-files'), ('--paths-only', '--summary'),
                      ('--exact-files', '--changed', 'all'), ('--exact-files', 'src'),
                      ('--exact-files', 'alias.py'), ('--paths-only', '--symbol', 'main'),
                      ('--exact-files', '--symbol', 'main'), ('--exact-files', 'src.main'),
                      ('--exact-files', '--scope', 'src'), ('--paths-only', '--scope', 'src')]:
            with self.subTest(args=extra):
                result = self.run_cli('AGENTS.md', *extra)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')

    def test_exact_read_never_runs_external_tools_or_opens_related_files(self):
        self.write('main.go', 'package main\nimport "example.test/app/util"\n')
        self.write('go.mod', 'module example.test/app\n')
        self.write('util/lib.go', 'package util\n')
        opened = []
        original_open = Path.open

        def record_open(path, *args, **kwargs):
            if path.is_relative_to(self.root):
                opened.append(path.relative_to(self.root).as_posix())
            return original_open(path, *args, **kwargs)

        command = [str(SCRIPT), '--root', str(self.root), '--exact-files', 'main.go']
        with mock.patch.object(Path, 'open', record_open), mock.patch.object(subprocess, 'Popen') as popen, \
                mock.patch.object(sys, 'argv', command), redirect_stdout(io.StringIO()):
            runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(opened, ['main.go'])
        popen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
