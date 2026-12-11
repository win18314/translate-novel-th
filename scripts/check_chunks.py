#!/usr/bin/env python3
"""
check_chunks.py - Check translated chunks against their sources, without a model.

For each chunk id it reports:
  failed   - no translation, no meta file, or a different paragraph count than
             the source (a sub-agent dropped, merged or split text). These chunks
             are not recorded; translate them again or have them reviewed.
  warnings - kana or English sentences left in the translation, Japanese
             punctuation, or a glossary term of the source whose Thai is missing.

It writes the ids that did not fail to <temp_dir>/record_ids.txt, ready for
`run_state.py record`, and prints a JSON report. Chunk ids come on standard
input (one per line, like record_ids.txt) or, with --all, every chunk that has
a source file.
"""

import argparse
import json
import os
import re
import sys

from manifest import chunk_file_name, chunk_id_from_file_name, list_chunk_files

if os.name == "nt":
    sys.exit("translate-book runs on macOS and Linux only. "
             "On Windows, run it in WSL (Windows Subsystem for Linux).")

from glossary import _appears_in_text, _term_appears_in_text, load_glossary  # noqa: E402
from run_state import read_chunk_ids  # noqa: E402

RECORD_IDS_FILE = 'record_ids.txt'
_PARAGRAPH_BREAK = re.compile(r'\n[ \t]*\n')
_KANA = re.compile(r'[ぁ-ゟ゠-ヿ]')
_JA_PUNCTUATION = re.compile(r'[「」『』。、]')
# Six Latin words in a row: a sentence left in English. Names and HP or MP do not reach six.
_ENGLISH_RUN = re.compile(r"[A-Za-z][A-Za-z'’-]*(?:[ ,]+[A-Za-z][A-Za-z'’-]*){5,}")
_LINE_LIMIT = 5


def paragraphs(text):
    """Blocks between blank lines, the unit the build counts to place images."""
    return [block for block in _PARAGRAPH_BREAK.split(text) if block.strip()]


def _lines_matching(pattern, text):
    lines = [n for n, line in enumerate(text.split('\n'), 1)
             if pattern.search(line) and not line.lstrip().startswith(('![', '<img'))]
    shown = ', '.join(map(str, lines[:_LINE_LIMIT])) + (' ...' if len(lines) > _LINE_LIMIT else '')
    return shown if lines else None


def check_chunk(temp_dir, chunk_id, glossary=None):
    """Return (failures, warnings) for one chunk, each a list of short sentences."""
    source_path = os.path.join(temp_dir, chunk_file_name(chunk_id))
    output_path = os.path.join(temp_dir, chunk_file_name(chunk_id, 'output'))
    meta_path = os.path.join(temp_dir, chunk_file_name(chunk_id, 'meta'))
    with open(source_path, encoding='utf-8') as f:
        source = f.read()
    try:
        with open(output_path, encoding='utf-8') as f:
            output = f.read()
    except FileNotFoundError:
        return ["no translation yet"], []
    except (OSError, UnicodeDecodeError) as e:
        return [f"translation cannot be read: {e}"], []
    if not output.strip():
        return ["translation is empty"], []

    failures, warnings = [], []
    if not os.path.isfile(meta_path):
        failures.append("no meta file: the sub-agent did not finish")
    src_count, out_count = len(paragraphs(source)), len(paragraphs(output))
    if src_count != out_count:
        failures.append(f"paragraphs: source {src_count}, translation {out_count}; "
                        f"text was {'dropped or merged' if out_count < src_count else 'split or added'}")

    for label, pattern in (("kana", _KANA), ("English sentence", _ENGLISH_RUN),
                           ("Japanese punctuation", _JA_PUNCTUATION)):
        found = _lines_matching(pattern, output)
        if found:
            warnings.append(f"{label} on line {found}")

    for term in (glossary or {}).get('terms', []):
        target = term.get('target', '')
        if target and _term_appears_in_text(term, source) and not _appears_in_text(target, output):
            warnings.append(f"term {term['source']!r}: {target!r} is not in the translation")
    return failures, warnings


def check_chunks(temp_dir, chunk_ids):
    glossary_path = os.path.join(temp_dir, 'glossary.json')
    glossary = load_glossary(glossary_path) if os.path.exists(glossary_path) else None
    report = {"checked": len(chunk_ids), "passed": [], "failed": {}, "warnings": {}}
    for chunk_id in chunk_ids:
        failures, warnings = check_chunk(temp_dir, chunk_id, glossary)
        if failures:
            report["failed"][chunk_id] = failures
        else:
            report["passed"].append(chunk_id)
        if warnings:
            report["warnings"][chunk_id] = warnings
    return report


def main():
    parser = argparse.ArgumentParser(description="Check translated chunks against their sources")
    parser.add_argument('temp_dir')
    parser.add_argument('--all', action='store_true',
                        help="Check every chunk that has a source file instead of reading ids from standard input")
    args = parser.parse_args()
    if not os.path.isdir(args.temp_dir):
        print(f"Error: Temp directory not found: {args.temp_dir}", file=sys.stderr)
        sys.exit(1)
    try:
        if args.all:
            chunk_ids = [chunk_id_from_file_name(name) for name in list_chunk_files(args.temp_dir)]
        elif sys.stdin is None or sys.stdin.isatty():
            raise ValueError("give the chunk ids on standard input, or --all")
        else:
            chunk_ids = read_chunk_ids(sys.stdin)
        report = check_chunks(args.temp_dir, chunk_ids)
        with open(os.path.join(args.temp_dir, RECORD_IDS_FILE), 'w', encoding='utf-8') as f:
            f.write(''.join(f"{chunk_id}\n" for chunk_id in report["passed"]))
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    report["record_ids_written"] = len(report["passed"])
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
