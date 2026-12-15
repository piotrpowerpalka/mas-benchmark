#!/usr/bin/env python3
"""Patch analyze_mas_runs.py for JADE-style timestamps and FIPA performatives."""
import argparse
from pathlib import Path
import shutil

REPLACEMENTS = [
    (r'\d{4}-\d\d-\d\dT[^;\s]+', r'\d{4}-\d\d-\d\d[T ][^;]+'),
    ("request = 'query' if workload == 'query' else 'cfp'", "requests = {'query', 'query-if', 'query-ref'} if workload == 'query' else {'cfp'}"),
    ('sender, recipient, performative, reply_with, cid, direction, ts = m.groups()', "sender, recipient, performative, reply_with, cid, direction, ts = m.groups()\n        performative = performative.strip().lower().replace('_', '-')\n        ts = ts.strip().replace('Z', '+00:00')"),
    ("if direction == 'S' and performative == request:", "if direction == 'S' and performative in requests:"),
]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', nargs='?', default='scripts/analyze_mas_runs.py')
    args = p.parse_args()
    path = Path(args.source)
    source = path.read_text(encoding='utf-8')
    updated = source
    # Apply each exact replacement only once to avoid partially patching an unexpected file.
    for old, new in REPLACEMENTS:
        if updated.count(old) != 1:
            raise SystemExit(f'Expected exactly one occurrence of {old!r}; no changes written.')
        updated = updated.replace(old, new, 1)
    # Validate the generated Python before changing or backing up the source.
    compile(updated, str(path), 'exec')
    backup = path.with_suffix(path.suffix + '.bak')
    if backup.exists():
        raise SystemExit(f'Backup already exists: {backup}; no changes written.')
    # Preserve the original file before writing the patched version.
    shutil.copy2(path, backup)
    path.write_text(updated, encoding='utf-8')
    print(f'Patched {path}; backup: {backup}')

if __name__ == '__main__':
    main()
