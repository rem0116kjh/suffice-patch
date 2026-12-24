---
name: suffice-patch
description: Collect bounded source, local dependencies, caller and test candidates, project instructions and Git changes before multi-file edits, monorepo package work (including Flutter and Dart), or review of existing changes. Also lists paths and reads exact files for sensitive projects. Not needed for a small edit to one known file.
metadata:
  version: "5.8.3"
---

# SufficePatch

Use the bundled read-only inspector from the project root. Python runs the
inspector; the project can use any supported language.

```sh
python3 -B <skill-dir>/scripts/collect_context.py packages/web/src/cart.ts --scope packages/web
python3 -B <skill-dir>/scripts/collect_context.py --changed all --scope packages/web
```

`<skill-dir>` is this skill's directory. Pass named files and explicitly requested
counterparts. Dotted Python paths from the root, such as
`pkg.rates` or `pkg.rates.calc_rate`, also work; bare function names do not. With no known files, pass a
directory for a bounded file map, then choose files based on the task:

```sh
python3 -B <skill-dir>/scripts/collect_context.py . --scope packages/api
```

For sensitive projects, start with `--paths-only` and then name the files
needed for the task with `--exact-files`. These modes skip automatic source
expansion. Exact reads include the file contents, so omit credentials, private
logs and user data. Use the companion `suffice-security` skill for defensive
changes to cookies, sessions, SQL queries, XSS and CSRF protection, API
permissions, privacy, dependencies, uploads, request limits, outbound requests,
response headers, CORS and account recovery or MFA.

```sh
python3 -B <skill-dir>/scripts/collect_context.py --paths-only --changed all --scope app
python3 -B <skill-dir>/scripts/collect_context.py --exact-files app/handler.py app/test_handler.py
```

In normal mode, use `--changed all`, `staged`, or `worktree` for existing changes.
Git selection of untracked files requires `--include-untracked`. Source bodies
reflect the working tree, even with `staged`. Check diffs for deleted files.
For a deleted file with a generic name like `main.py`, provide `--symbol`
to search for references.
`--summary` still reads source to compute hashes. Use it for triage, then
read the required source before editing. `--format json` enables structured consumers.
Read [CLI details](references/cli.md) for these modes and the JSON contract.

For Flutter or Dart, pass a `.dart` file and scope its package root to include
`test/` and `integration_test/`. The inspector follows local library directives
and looks for matching tests and references.

The inspector reads source, resolvable local imports, matching references/tests,
ancestor `AGENTS.md`, nearby manifests, bounded Git status and file-scoped diffs.
Use its output directly. Python imports use AST; other imports are limited
static hints. Within bounded reference results, code ranks first, followed by
language match, filename overlap and shared path depth. If any target is code,
documents and configuration found only by text match get a notice with up to
five paths. Explicit targets, instructions, manifests and imports can still load.
Candidates are not a complete dependency graph. Follow reported
alias, generated-code, build-tag and dynamic-reference gaps with targeted reads.

Repeat `--scope` for relevant packages. In normal mode it bounds discovery, references and
automatic changed-file selection; connected local imports can cross scopes
inside the repository. Explicit file targets are retained regardless of scope.
Ancestor instructions, manifests and Git status can also extend beyond the scope.
With `--scope`, directory maps list only paths inside both a requested directory and a scope.
Use `--symbol` to narrow ambiguous references. Default limits are 16 source files,
40,000 source bytes, 200 search candidates, and 5 seconds per search. Directory
maps do not load file contents. Increase limits only when the missing evidence
justifies it. Divide larger work by dependency or behavior, then run the required
integration checks across affected packages; do not treat one bounded read as a
whole-repository review.

Read declared project commands before executing them. The inspector never runs
project code or installs dependencies. Use the project's actual tooling and
required integration/data-integrity checks. Preserve unrelated work and already
correct code. Keep dependent edits and checks sequential; stop on failure.
Report changed behavior, actual checks and coverage limits. Performance evidence
is version-specific; using this helper alone does not prove token or time savings.
