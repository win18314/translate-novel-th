#!/usr/bin/env python3
"""
prepare_tasks.py - Write one task file per chunk for the translating sub-agents.

Each <temp_dir>/task_chunk<NNNN>.md holds the whole translation prompt of
translator_prompt.md with this chunk's term table, the character sheet, the
neighbor excerpts and the settings of <temp_dir>/translation_settings.json
filled in, so the main agent spawns each sub-agent with one short sentence
instead of retyping the prompt. With --review it writes
review_chunk<NNNN>.md from reviewer_prompt.md instead, with the problems
check_chunks.py finds in the chunk.

Chunk ids come on standard input, one per line (<temp_dir>/batch_ids.txt).
It prints JSON: the task files with the model tier, the effort and the Claude
model name to spawn each with.
"""

import argparse
import json
import os
import re
import sys

from manifest import chunk_file_name

if os.name == "nt":
    sys.exit("translate-book runs on macOS and Linux only. "
             "On Windows, run it in WSL (Windows Subsystem for Linux).")

from check_chunks import check_chunk  # noqa: E402
from chunk_context import format_for_prompt, get_neighbor_context  # noqa: E402
from glossary import format_terms_for_prompt, load_glossary, select_terms_for_chunk  # noqa: E402
from run_state import read_chunk_ids  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = 'translation_settings.json'
SETTINGS = {
    'source_lang': {'ja': 'Japanese', 'en': 'English'},
    'novel_type': {'ln': 'light novel', 'wn': 'web novel'},
    'honorifics': {'keep': 'keep', 'localize': 'localize'},
    'translator_mode': {'standard': None, 'quality': None},
    'review': {'off': None, 'on': None},
}
# (tier, effort) to spawn a sub-agent with. A tier is a runtime-neutral model
# level: "mid" is the runtime's balanced model, "top" its strongest. Claude Code
# names them with CLAUDE_MODEL; other runtimes map the tier to their own models.
TRANSLATOR = {'standard': ('mid', 'medium'), 'quality': ('top', 'medium')}
REVIEWER = ('top', 'high')
CLAUDE_MODEL = {'mid': 'sonnet', 'top': 'opus'}
_PLACEHOLDER = re.compile(r'\{([A-Z_]+)\}')
_OPTIONAL = re.compile(r'^\[\[if ([A-Z_]+)\]\]\n(.*?)^\[\[end\]\]\n', re.M | re.S)


def load_settings(temp_dir):
    path = os.path.join(temp_dir, SETTINGS_FILE)
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"{SETTINGS_FILE} not found in {temp_dir}: write it first (Step 3.2)") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"{SETTINGS_FILE} is not valid JSON: {e.msg}") from None
    if not isinstance(data, dict):
        raise ValueError(f"{SETTINGS_FILE} must be a JSON object")
    defaults = {'honorifics': 'keep', 'translator_mode': 'standard', 'review': 'off'}
    settings = {}
    for key, allowed in SETTINGS.items():
        value = data.get(key, defaults.get(key))
        if value not in allowed:
            raise ValueError(f"{SETTINGS_FILE}: {key} must be one of {sorted(allowed)}, got {value!r}")
        settings[key] = value
    return settings


def fill(template, values):
    """Drop each [[if NAME]] block whose value is empty, then fill {NAME} in one pass,
    so book text that holds a brace pattern is never filled again."""
    template = _OPTIONAL.sub(lambda m: m.group(2) if values.get(m.group(1)) else '', template)
    return _PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), template)


def _read_optional(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().strip()
    except FileNotFoundError:
        return ''


def prepare(temp_dir, chunk_ids, review=False):
    settings = load_settings(temp_dir)
    glossary_path = os.path.join(temp_dir, 'glossary.json')
    glossary = load_glossary(glossary_path) if os.path.exists(glossary_path) else None
    with open(os.path.join(SCRIPT_DIR, 'reviewer_prompt.md' if review else 'translator_prompt.md'),
              encoding='utf-8') as f:
        template = f.read()
    base = os.path.abspath(temp_dir)
    common = {
        'SOURCE_LANGUAGE': SETTINGS['source_lang'][settings['source_lang']],
        'NOVEL_TYPE': SETTINGS['novel_type'][settings['novel_type']],
        'HONORIFICS': settings['honorifics'],
        'CUSTOM_INSTRUCTIONS': _read_optional(os.path.join(temp_dir, 'custom_instructions.md')),
        'CHARACTER_SHEET': _read_optional(os.path.join(temp_dir, 'characters.md')) or '(none yet)',
        'SERIES_CONTEXT': _read_optional(os.path.join(temp_dir, 'context.md')),
    }
    tier, effort = REVIEWER if review else TRANSLATOR[settings['translator_mode']]
    tasks = []
    for chunk_id in chunk_ids:
        source_name = chunk_file_name(chunk_id)
        with open(os.path.join(temp_dir, source_name), encoding='utf-8') as f:
            source = f.read()
        values = dict(common,
                      CHUNK_FILE=os.path.join(base, source_name),
                      OUTPUT_FILE=os.path.join(base, chunk_file_name(chunk_id, 'output')),
                      META_FILE=os.path.join(base, chunk_file_name(chunk_id, 'meta')),
                      REVIEW_FILE=os.path.join(base, f"review_{chunk_id}.txt"),
                      TERM_TABLE=format_terms_for_prompt(select_terms_for_chunk(glossary, source))
                      if glossary else '',
                      NEIGHBOR_CONTEXT=format_for_prompt(get_neighbor_context(temp_dir, source_name)))
        if review:
            failures, warnings = check_chunk(temp_dir, chunk_id, glossary)
            values['ISSUES'] = '\n'.join(f"- {issue}" for issue in failures + warnings) or \
                "- nothing; review the whole translation"
        task_file = os.path.join(base, f"{'review' if review else 'task'}_{chunk_id}.md")
        with open(task_file, 'w', encoding='utf-8') as f:
            f.write(fill(template, values))
        tasks.append({"chunk_id": chunk_id, "task_file": task_file, "tier": tier, "effort": effort,
                      "claude_model": CLAUDE_MODEL[tier]})
    return {"tasks": tasks,
            "spawn_prompt": "Read the file <task_file> and do exactly what it says."}


def main():
    parser = argparse.ArgumentParser(description="Write the sub-agent task file of each chunk")
    parser.add_argument('temp_dir')
    parser.add_argument('--review', action='store_true',
                        help="Write review tasks for chunks already translated instead of translation tasks")
    args = parser.parse_args()
    if not os.path.isdir(args.temp_dir):
        print(f"Error: Temp directory not found: {args.temp_dir}", file=sys.stderr)
        sys.exit(1)
    try:
        if sys.stdin is None or sys.stdin.isatty():
            raise ValueError("give the chunk ids on standard input")
        print(json.dumps(prepare(args.temp_dir, read_chunk_ids(sys.stdin), args.review),
                         ensure_ascii=False, indent=1))
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
