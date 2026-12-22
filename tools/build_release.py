"""Build or verify the local installation ZIPs. Never install or publish them."""
import argparse
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
MANIFEST = DIST / 'release.json'
FILES = (
    'SKILL.md', 'scripts/collect_context.py', 'scripts/context_git.py',
    'scripts/context_languages.py', 'references/cli.md',
    'skills/suffice-security/SKILL.md', 'skills/suffice-security/agents/openai.yaml',
    'skills/suffice-security/references/browser.md',
    'skills/suffice-security/references/data.md',
    'skills/suffice-security/references/operations.md',
    'skills/suffice-security/references/network.md',
    'skills/suffice-security/references/identity.md',
)
LATEST = 'suffice-patch.zip'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build_zip(files, released):
    buffer = io.BytesIO()
    stamp = (released.year, released.month, released.day, 0, 0, 0)
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo('suffice-patch/' + name, stamp)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buffer.getvalue()


def verify_zip(data, files):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.namelist() != ['suffice-patch/' + name for name in files]:
            raise SystemExit('Unexpected ZIP members')
        for name, expected in files.items():
            if archive.read('suffice-patch/' + name) != expected:
                raise SystemExit('Stale ZIP member: ' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true', help='Verify files, archives and hashes without writing')
    action.add_argument('--build', type=date.fromisoformat, metavar='YYYY-MM-DD', help='Build with a fixed release date')
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    files = {name: (ROOT / name).read_bytes() for name in FILES}
    version = subprocess.check_output(
        [sys.executable, '-B', str(ROOT / 'scripts/collect_context.py'), '--version'], text=True
    ).strip().removeprefix('SufficePatch ')
    for name, data in files.items():
        if name.endswith('SKILL.md') and f'  version: "{version}"' not in data.decode().splitlines():
            raise SystemExit('Version mismatch in ' + name)
    versioned = f'suffice-patch-v{version}.zip'
    hashes = {name: digest(data) for name, data in files.items()}
    historical = {name: value for name, value in manifest['archives'].items() if name not in (LATEST, versioned)}
    for name, value in historical.items():
        if digest((DIST / name).read_bytes()) != value:
            raise SystemExit('Historical archive mismatch: ' + name)
    if args.build:
        data = build_zip(files, args.build)
        verify_zip(data, files)
        checksum = digest(data)
        manifest.update(version=version, date=args.build.isoformat(), files=hashes,
                        archives={versioned: checksum, LATEST: checksum, **historical})
        for name in (versioned, LATEST):
            (DIST / name).write_bytes(data)
        MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    if manifest['version'] != version or manifest['files'] != hashes:
        raise SystemExit('Release manifest does not match the source files')
    for name in (versioned, LATEST):
        data = (DIST / name).read_bytes()
        if digest(data) != manifest['archives'].get(name) or digest(data) != manifest['archives'].get(versioned):
            raise SystemExit('Archive checksum mismatch: ' + name)
        verify_zip(data, files)
    print(f'Verified v{version} | {len(files)} files | {len(manifest["archives"])} archive hashes')


if __name__ == '__main__':
    main()
