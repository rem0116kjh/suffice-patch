#!/usr/bin/env python3
"""Collect bounded source, local dependencies, textual references, and Git changes.

Read-only: project code, dependency managers, builds, and tests are never executed.
"""
import argparse
from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

# A sibling module keeps language heuristics separate from traversal and budgets.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from context_languages import AnalysisCache, analyze, dart_test_candidates, discover_manifests, language_for, CODE_SUFFIXES, SUPPORTED_SUFFIXES
from context_git import changed_files, prepare_git

VERSION = '5.8.3'

EXCLUDED_DIRS = ('.git', '.agents', '.claude', 'node_modules', 'vendor', '.venv', 'venv',
                 '__pycache__', '.next', '.nuxt', '.cache', '.dart_tool', '.pub-cache', 'dist', 'build', 'target',
                 'coverage', 'Pods', '.gradle', 'bin', 'obj')
GENERIC_NAMES = {'index', 'main', 'lib', 'mod', '__init__', 'package', 'config', 'test', 'tests'}


def directory_map_roots(directories, scopes):
    """Intersect requested directory trees with scopes and search each subtree once."""
    roots = set()
    for directory in directories:
        if not scopes or any(directory.is_relative_to(scope) for scope in scopes):
            roots.add(directory)
        else:
            roots.update(scope for scope in scopes if scope.is_relative_to(directory))
    return sorted(path for path in roots if roots.isdisjoint(path.parents))


def bounded_command(command, cwd, timeout=5, cap=16000):
    """Drain both pipes concurrently with bounded memory, terminating on overflow."""
    # Git must not fetch missing objects: a repository's config can name the command it runs.
    # GIT_NO_LAZY_FETCH needs Git 2.44+; an empty protocol list covers older versions.
    env = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_ALLOW_PROTOCOL': ''}
    proc = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    buffers = [bytearray(), bytearray()]
    overflow = threading.Event()

    def drain(stream, index, limit):
        try:
            while True:
                chunk = stream.read(4096)
                if not chunk:
                    break
                available = limit - len(buffers[index])
                buffers[index].extend(chunk[:max(0, available)])
                if len(chunk) > available:
                    overflow.set()
                    try:
                        proc.kill()
                    except ProcessLookupError:
                        pass
                    break
        finally:
            stream.close()

    readers = [threading.Thread(target=drain, args=(proc.stdout, 0, cap), daemon=True),
               threading.Thread(target=drain, args=(proc.stderr, 1, 2000), daemon=True)]
    for thread in readers:
        thread.start()
    timed_out = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        proc.kill()
        proc.wait()
    for thread in readers:
        thread.join(timeout=1)
    return proc.returncode, bytes(buffers[0]), bytes(buffers[1]), overflow.is_set(), timed_out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('targets', nargs='*', help='Repository-relative files, directories, or Python modules/functions')
    parser.add_argument('--version', action='version', version='SufficePatch ' + VERSION)
    parser.add_argument('--changed', choices=('all', 'staged', 'worktree'), help='Select changed tracked files; sources always reflect the working tree')
    parser.add_argument('--include-untracked', action='store_true', help='Also select untracked files with --changed all/worktree')
    parser.add_argument('--format', choices=('text', 'json'), default='text')
    parser.add_argument('--summary', action='store_true', help='Return paths, hashes and notices without source bodies or diffs')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--paths-only', action='store_true',
                           help='List literal paths or Git changes without source analysis, hashes, diffs or global status')
    selection.add_argument('--exact-files', action='store_true',
                           help='Read only named regular files, without Git, imports, manifests or reference search')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--max-files', type=int, default=16)
    parser.add_argument('--max-bytes', type=int, default=40000)
    parser.add_argument('--scope', action='append', default=[], help='Limit file discovery/reference search to this directory; repeatable')
    parser.add_argument('--symbol', action='append', default=[], help='Search an exact identifier instead of inferred target identifiers')
    parser.add_argument('--max-search-matches', type=int, default=200)
    parser.add_argument('--search-timeout', type=float, default=5)
    args = parser.parse_args()
    if not args.targets and not args.changed:
        parser.error('provide targets or --changed all/staged/worktree')
    if args.include_untracked and args.changed not in ('all', 'worktree'):
        parser.error('--include-untracked requires --changed all or worktree')
    if args.exact_files and args.changed:
        parser.error('--exact-files requires explicit files and cannot use --changed')
    if args.paths_only and args.summary:
        parser.error('--summary reads source to compute hashes and cannot use --paths-only')
    limited = args.paths_only or args.exact_files
    if limited and args.symbol:
        parser.error('--symbol requires content search and cannot be used with --paths-only or --exact-files')
    try:
        root = args.root.resolve(strict=True)
    except (OSError, RuntimeError):
        parser.error('root must be an existing directory')
    if not root.is_dir():
        parser.error('root must be an existing directory')
    if not math.isfinite(args.search_timeout) or min(args.max_files, args.max_bytes, args.max_search_matches, args.search_timeout) <= 0:
        parser.error('limits must be positive')
    if args.max_bytes >= sys.maxsize:
        parser.error(f'--max-bytes must be less than {sys.maxsize}')
    if any(not re.fullmatch(r'[\w$][\w$.-]{0,127}', s) for s in args.symbol):
        parser.error('symbols must be identifiers of at most 128 characters')
    loaded, pending, notices = {}, deque(), []
    seen_paths, seen_files, target_symbols = set(), set(), {}
    remaining = args.max_bytes
    mode = 'paths-only' if args.paths_only else 'exact-files' if args.exact_files else 'context'
    report = {'schema_version': 1, 'version': VERSION, 'root': '.' if limited else str(root),
              'mode': mode, 'languages': [], 'source_count': 0, 'source_bytes': 0,
              'summary': args.summary, 'file_map': [], 'changes': [], 'sources': [],
              'limits': {'max_files': args.max_files, 'max_bytes': args.max_bytes,
                         'max_search_matches': args.max_search_matches, 'search_timeout': args.search_timeout},
              'git': {}, 'search': {}, 'notices': []}

    def inside(path):
        try:
            resolved = path.resolve()
        except (OSError, RuntimeError):
            return None
        return resolved if resolved.is_relative_to(root) else None

    def relative(path):
        return str(path.relative_to(root))

    scopes = []
    for name in args.scope:
        path = inside(root / name)
        if path is None or not os.path.isdir(path):
            parser.error('scope must be an existing directory inside root: ' + name)
        if path not in scopes:
            scopes.append(path)

    git = prepare_git(root, bounded_command, notices) if args.changed or not limited else None
    if args.changed:
        try:
            report['changes'] = changed_files(git, root, scopes, args.changed, args.include_untracked,
                                               args.max_search_matches, args.search_timeout,
                                               bounded_command, notices)
        except ValueError as error:
            parser.error(str(error))
        if not args.paths_only:
            notices.append('Changed-file selection uses Git status; source bodies are current working-tree files, including unstaged edits.')
        if not report['changes']:
            notices.append('No matching Git changes selected; no repository-wide source fallback.')

    def add(path, reason):
        if path in seen_paths:
            return
        seen_paths.add(path)
        resolved = inside(path)
        if resolved is None:
            notices.append(f'Outside root, not read: {path}')
        elif resolved not in seen_files and os.path.isfile(resolved):
            seen_files.add(resolved)
            pending.append((resolved, reason))

    def resolve_target(name):
        direct = inside(root / name)
        if direct and os.path.exists(direct):
            return direct
        parts = name.split('.')
        # Never reinterpret a missing filename as a different Python source.
        if limited or Path(name).suffix.lower() in SUPPORTED_SUFFIXES or not all(p.isidentifier() for p in parts):
            return None
        for size in range(len(parts), 0, -1):
            for base_dir in (root, root / 'src'):
                base = base_dir.joinpath(*parts[:size])
                for candidate in (base.with_suffix('.py'), base / '__init__.py'):
                    found = inside(candidate)
                    if found and os.path.isfile(found):
                        return found
        return None

    targets, directories = [], []
    for name in args.targets:
        target = resolve_target(name)
        if limited:
            if target is None or target != root / name:
                parser.error('limited modes require existing literal paths inside root without symlinks or ".."')
            if args.exact_files or not target.is_dir():
                if not target.is_file() or (scopes and not any(target.is_relative_to(p) for p in scopes)):
                    parser.error('expected a regular file inside the requested scope')
        if target is None:
            notices.append(f'Target not found inside root: {name}')
        elif target.is_dir():
            if target not in directories:
                directories.append(target)
        elif not os.path.isfile(target):
            notices.append(f'Target is not a regular file: {name}')
        elif target not in targets:
            targets.append(target)
    if not targets and not directories and not args.changed:
        parser.error('; '.join(notices))

    def rg_path(path):
        # Even after "--", ripgrep interprets a bare "-" as standard input.
        name = relative(path)
        return './-' if name == '-' else name

    def rg_base():
        command = ['rg', '--no-config', '--hidden']
        for directory in EXCLUDED_DIRS:
            command.extend(['--glob', '!' + directory + '/**', '--glob', '!**/' + directory + '/**'])
        command.extend(['--sort', 'path', '--glob', '!*.min.*', '--glob', '!*.map', '--glob', '!*.lock', '--glob', '!package-lock.json'])
        return command

    def search_paths(command, label, rank=None):
        try:
            code, output, error, overflow, timed_out = bounded_command(
                command, root, args.search_timeout, min(131072, max(8192, args.max_search_matches * 512)))
        except OSError as error:
            notices.append(f'{label} unavailable: {type(error).__name__}')
            return []
        # Only complete NUL-terminated paths are usable after truncation/timeout.
        rows = output.split(b'\0')[:-1]
        paths, path_seen = [], set()
        for row in rows:
            path = inside(root / os.fsdecode(row))
            if path and path not in path_seen and path.is_file():
                path_seen.add(path)
                paths.append(path)
                # Ranked searches see every bounded row before the candidate cap applies.
                if rank is None and len(paths) > args.max_search_matches:
                    break
        if len(paths) > args.max_search_matches:
            overflow = True
        if overflow:
            hint = 'Narrow --scope.' if '--files' in command else 'Narrow --scope or --symbol.'
            notices.append(f'{label} limit reached; only up to {args.max_search_matches} candidates retained. {hint}')
        if timed_out:
            notices.append(f'{label} timed out; results are incomplete. Narrow --scope.')
        if code not in (0, 1) and not (overflow or timed_out):
            detail = f'exit {code}' if limited else error.decode(errors='replace')[:300]
            notices.append(label + ' failed: ' + detail)
        if rank is not None:
            matches = sorted(paths, key=rank)[:args.max_search_matches]
            if matches or (code in (0, 1) and not (overflow or timed_out)):
                report['search']['matching_files'] = len(matches)
            return matches
        return sorted(paths[:args.max_search_matches])

    if directories:
        map_roots = directory_map_roots(directories, scopes)
        if map_roots:
            command = [*rg_base(), '--files', '--null', '--', *map(rg_path, map_roots)]
            report['file_map'] = [relative(path) for path in search_paths(command, 'File discovery')]
            notices.append('Directory target: choose specific files from the map and run again; no directory contents were loaded automatically.')
        else:
            notices.append('Directory targets and scopes do not overlap. No directory entries were added.')

    if args.paths_only:
        # Git records already carry status and rename information. Keep them separate
        # from the map so even a deleted path needs no corresponding file read.
        paths = list(dict.fromkeys([*map(relative, targets), *report['file_map']]))
        if len(paths) > args.max_search_matches:
            notices.append('File map limit reached. Narrow the targets or scope.')
        report['file_map'] = paths[:args.max_search_matches]
        notices.append('Paths only. No source bodies, hashes or diffs collected. Filenames may be sensitive.')
        return emit_report(report, notices, args.format, show_map=bool(args.targets))

    explicit_targets = set(targets)
    current_paths = explicit_targets | {root / c['path'] for c in report['changes'] if c['status'] != 'D '}
    changed_paths = []
    for change in report['changes']:
        for name in (change['path'], change['original_path']):
            if name is None:
                continue
            path = root / name
            changed_paths.append(name)
            if path not in current_paths:
                # A replacement at a deleted or renamed path is a separate file.
                seen_paths.add(path)
                notices.append('Historical Git path only; inspect its diff and references: ' + name)
            elif path.is_dir():
                notices.append('Changed directory/submodule not loaded: ' + name)
                continue
            if path not in targets:
                targets.append(path)
                if path in current_paths and not path.is_file():
                    notices.append('Deleted or missing changed source; inspect its diff and references: ' + name)

    # Explicit targets get priority; scoped discovery never silently expands them.
    for target in targets:
        add(target, 'requested target' if target in explicit_targets else 'Git changed target')

    def add_related(target):
        for directory in [target.parent, *target.parent.parents]:
            if not directory.is_relative_to(root):
                break
            add(directory / 'AGENTS.md', 'project instructions')
        manifests = discover_manifests(target, root, notices)
        for manifest in manifests:
            add(manifest, 'project manifest; inspect declared checks without executing it')
        if target.suffix == '.dart' and manifests:
            for test in dart_test_candidates(target, manifests[0].parent, root):
                if not scopes or any(test.is_relative_to(scope) for scope in scopes):
                    add(test, 'Dart test candidate')

    if not args.exact_files:
        analysis_cache = AnalysisCache(root)
        for target in targets:
            add_related(target)

    def is_code(path):
        return path.suffix.lower() in CODE_SUFFIXES

    def match_rank(path):
        """Code first, then the targets' languages, tests named after a target, and nearby paths."""
        named = any(t.stem not in GENERIC_NAMES and t.stem in path.stem and t.stem != path.stem for t in targets)
        shared = max(len(Path(os.path.commonpath((t, path))).parts) for t in targets)
        return (not is_code(path), language_for(path) not in {language_for(t) for t in targets},
                not named, -shared, str(path))

    def drain():
        nonlocal remaining
        while pending:
            if len(loaded) >= args.max_files:
                notices.append('File limit reached; additional context may exist.')
                return
            path, reason = pending.popleft()
            try:
                with path.open('rb') as stream:
                    # Size the allocation to the actual file even for large user budgets.
                    size = os.fstat(stream.fileno()).st_size
                    if size > remaining:
                        notices.append(f'Byte limit: source omitted, not truncated: {relative(path)}')
                        continue
                    raw = stream.read(size + 1)
            except OSError as error:
                notices.append(f'Source unavailable: {relative(path)} ({type(error).__name__})')
                continue
            if len(raw) != size:
                notices.append(f'Source size changed during read, omitted: {relative(path)}')
                continue
            if b'\0' in raw:
                notices.append(f'Binary source omitted: {relative(path)}')
                continue
            try:
                source = raw.decode('utf-8')
            except UnicodeDecodeError:
                notices.append(f'Non-UTF-8 source omitted: {relative(path)}')
                continue
            remaining -= len(raw)
            loaded[path] = (source, reason, hashlib.sha256(raw).hexdigest())
            if args.exact_files:
                continue
            symbols, imports, warnings = analyze(path, source, root, cache=analysis_cache)
            if path in targets:
                target_symbols[path] = symbols
            notices.extend(warnings)
            for dependency in imports:
                add(dependency, 'local import')

    drain()
    if targets and not args.exact_files:
        symbols = set(args.symbol)
        if not symbols:
            for path in targets:
                if path.stem not in GENERIC_NAMES:
                    symbols.add(path.stem)
                symbols.update(target_symbols.get(path, ()))
        searchable = {s for s in symbols if s and len(s) <= 128 and '\n' not in s}
        if searchable != symbols:
            notices.append('Reference symbols containing a newline or exceeding 128 characters omitted. Use --symbol.')
        symbols = searchable
        if len(symbols) > 32:
            notices.append('Symbol limit reached; searching 32 identifiers. Use --symbol for a specific operation.')
        symbols = sorted(symbols)[:32]
        if len(loaded) >= args.max_files or remaining == 0:
            limit = 'Byte' if remaining == 0 else 'File'
            notices.append(f'{limit} limit reached; caller/test search skipped. Additional context may exist.')
        elif symbols:
            pattern = r'(^|[^\w$])(?:' + '|'.join(re.escape(s) for s in symbols) + r')([^\w$]|$)'
            # Positive --glob overrides ignore files. A type keeps ignore rules in force.
            suffixes = ','.join(sorted(s[1:] for s in SUPPORTED_SUFFIXES))
            command = [*rg_base(), '-l', '--null', '--type-add', 'suffice:*.{C,' + suffixes + '}',
                       '--type-add', 'suffice:Dockerfile', '--type-add', 'suffice:Makefile',
                       '--type', 'suffice', '--', pattern, *map(rg_path, scopes or [root])]
            matches = search_paths(command, 'Caller/test search', match_rank)
            code_target = any(map(is_code, targets))
            for path in matches:
                if not code_target or is_code(path):
                    add(path, 'matching caller or test; textual match')
            drain()
            if code_target:
                # A matching caller may itself import a configuration file.
                listed = [relative(p) for p in matches if not is_code(p) and p not in seen_files and p not in seen_paths]
                if listed:
                    shown = []
                    for name in listed:
                        if len(', '.join([*shown, name])) <= 400:
                            shown.append(name)
                        if len(shown) == 5:
                            break
                    notice = f'{len(listed)} document/configuration match(es) not loaded'
                    if shown:
                        notice += '; name one to read it: ' + ', '.join(shown)
                        if len(shown) < len(listed):
                            notice += f' and {len(listed) - len(shown)} more'
                    else:
                        notice += '; paths too long to display.'
                    notices.append(notice)
        else:
            notices.append('No specific target symbols found; use --symbol or inspect references directly.')
    report['source_count'] = len(loaded)
    report['source_bytes'] = args.max_bytes - remaining
    report['languages'] = sorted({language_for(p) for p in targets})
    for path, (source, reason, digest) in loaded.items():
        item = {'path': relative(path), 'reason': reason, 'sha256': digest,
                'language': language_for(path), 'bytes': len(source.encode('utf-8'))}
        if not args.summary:
            item['content'] = source
        report['sources'].append(item)

    git_paths = list(dict.fromkeys([*[relative(p) for p in loaded], *changed_paths]))
    if args.exact_files:
        notices.append('Exact files only. Git and automatic discovery skipped. Current files may contain private data.')
    elif git is not None and git_paths:
        commands = [('GIT STATUS', [*git, 'status', '--short', '--ignore-submodules=all', '--', '.'])]
        if args.summary:
            notices.append('Summary mode: source bodies and Git diffs omitted; request full context before editing.')
        else:
            commands += [('GIT DIFF', [*git, 'diff', '--no-ext-diff', '--no-textconv', '--ignore-submodules=all', '--', *git_paths]),
                         ('GIT STAGED DIFF', [*git, 'diff', '--no-ext-diff', '--no-textconv', '--ignore-submodules=all', '--cached', '--', *git_paths])]
        for title, command in commands:
            try:
                code, output, error, overflow, timed_out = bounded_command(command, root, cap=12000)
                report['git'][title] = {'output': output.decode(errors='replace'), 'returncode': code,
                                         'truncated': overflow, 'timed_out': timed_out}
                if code and not (overflow or timed_out):
                    notices.append(title + ' unavailable: ' + error.decode(errors='replace')[:300])
                if overflow or timed_out:
                    notices.append(title + ' truncated or timed out; read the relevant full diff before editing.')
            except OSError as error:
                notices.append(title + ' unavailable: ' + type(error).__name__)
    elif not git_paths:
        notices.append('Git inspection skipped: no source loaded; no repository-wide fallback.')
    if not args.exact_files:
        notices.append('References are textual candidates, not a complete call graph. Dynamic imports, aliases, generated code, and external packages may need targeted follow-up.')
    emit_report(report, notices, args.format, show_map=bool(directories))


def single_line(text):
    """Keep control characters in path and notice fields from creating extra lines."""
    return text if text.isprintable() else json.dumps(text, ensure_ascii=True)


def emit_report(report, notices, output_format, *, show_map):
    notice_budget = 6000
    for notice in dict.fromkeys(notices):
        text = notice if len(notice) <= 500 else notice[:485] + '... [truncated]'
        if len(text) + 1 > notice_budget:
            report['notices'].append('Further notices omitted; narrow the targets or scope.')
            break
        report['notices'].append(text)
        notice_budget -= len(text) + 1
    if output_format == 'json':
        # ASCII escaping also round-trips filesystem names containing surrogate bytes.
        print(json.dumps(report, ensure_ascii=True, separators=(',', ':')))
        return
    if show_map:
        print('FILE MAP (bounded paths; contents are not loaded):')
        for path in report['file_map']:
            suffix = '... [path truncated, see --format json]' if len(path) > 400 else ''
            print('PATH: ' + single_line(path[:400]) + suffix)
    for change in report['changes']:
        suffix = ' from ' + json.dumps(change['original_path']) if change['original_path'] else ''
        print('CHANGE: ' + change['status'] + ' ' + json.dumps(change['path']) + suffix)
    if 'matching_files' in report['search']:
        print(f"Caller/test search: {report['search']['matching_files']} matching files (textual, not a complete call graph).")
    print(f"ROOT: {single_line(report['root'])}\nSources returned: {report['source_count']}; source bytes: {report['source_bytes']}")
    if report['languages']:
        print('Languages: ' + ', '.join(report['languages']))
    for item in report['sources']:
        print(f"\nFILE: {single_line(item['path'])} | {item['reason']} | SHA256: {item['sha256']}")
        if 'content' in item:
            print(item['content'])
    for title, item in report['git'].items():
        print(f"\n{title}:\n{item['output']}")
    print('\nLIMITS / FOLLOW-UP:')
    for notice in report['notices']:
        print(single_line(notice))


if __name__ == '__main__':
    main()
