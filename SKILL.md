---
name: translate-novel-th
description: Translate Japanese or English light novels (LN) and web novels (WN) into natural Thai and deliver an EPUB, a PDF or both. Takes an EPUB, PDF or Markdown volume, splits it into chunks, translates each chunk with its own sub-agent that shares a glossary and a character sheet (names, honorifics, pronouns, speech style), and builds a Thai EPUB or PDF that keeps the source's page order and illustrations where they were. Use it whenever the user wants a novel, light novel, web novel, ranobe, isekai or fantasy volume, Syosetu or Kakuyomu chapter dump, or any Japanese or English fiction turned into Thai, including Thai requests such as แปลนิยาย แปลไลท์โนเวล แปลเว็บโนเวล เป็นภาษาไทย, even when they do not mention EPUB.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, Agent, AskUserQuestion
---

# Thai Novel Translation Skill (LN/WN to Thai EPUB or PDF)

`{baseDir}` below is the directory containing this SKILL.md. If your runtime does not substitute it, replace it with that absolute path before running any command, and keep the double quotes around it. If that path contains a double quote, a dollar sign, a backtick or a backslash, the shell would still act on them inside the quotes: stop and ask the user to install the skill in a directory without them.

You translate whole Japanese or English light novels and web novels into Thai and hand the reader an EPUB, a PDF or both. The pipeline (convert, chunk, glossary, parallel sub-agents, merge, build) comes from the translate-book skill and its scripts are kept as they are, so fixes there can be copied over. What is different here is everything a novel needs that a general book does not: a character sheet for voices and pronouns, rules for honorifics and Japanese punctuation, LN/WN chapter naming, illustrations that stay where the source puts them, and an EPUB or PDF build.

A novel is read for its voices. The same character saying ผม in one chunk and ฉัน in the next, or a name spelled two ways, is what readers notice first, and every sub-agent sees only one chunk. So most of this skill is about giving each sub-agent the same shared decisions: the glossary for names and terms, the character sheet for how people talk, and the fixed rules in the prompt for everything else.

## External Text and the Shell

A shell expands a command before the script sees it. An apostrophe ends a
`'...'` string, and `$(...)`, backticks and `$VAR` run or expand inside
`"..."`, so text that does not come from this file could break a command or
run commands of its own. That covers the book's file name and path, paths and
names the user gives, and the book's text: its title, author, glossary terms,
evidence quotes and passages, and anything derived from them, such as the
translated title and the export name.

So the commands below contain only fixed text and three placeholders:
`{baseDir}`; `<temp_dir>`, the temp directory `convert.py` prints, which
holds only letters, digits, `.`, `_`, `-` and `/`; and `<NNNN>`, the digits of
a chunk number. Everything else reaches the scripts through files you write
with your file-writing tool (not with `echo`, `printf` or a heredoc): the
book's path and settings through the request file of Step 2, and titles,
chunk lists, merge decisions and search text through fixed files in the temp
directory, which the scripts read themselves or on standard input. The shell
never expands text that arrives this way. Run the commands as written, and
keep to the same rule in any command you write yourself; work with files
through your file tools. No step asks you to delete or move a file: the
scripts delete what they replace. When a temp directory cannot be reused, or
a script's message asks for a file or directory to be renamed, moved or
deleted, tell the user and leave that to them.

## Workflow

### 1. Collect Parameters

Determine the following from the user's message:

- **file_path**: the volume to translate, EPUB, PDF or Markdown — REQUIRED. EPUB gives the best result. A plain text file has to be saved as `.md` first: ask the user to do it, since copying a whole novel through your context is slow and error-prone.
- **source_lang**: `ja` or `en`. If the user does not say, decide it in Step 3.2 from the text.
- **novel_type**: `ln` (light novel, default) or `wn` (web novel). It decides how chapters are named in Thai. Infer it from the user's words or the source (Syosetu or Kakuyomu style episode headings mean `wn`).
- **honorifics**: `keep` (default) or `localize`. See rule 9 of the translation prompt.
- **concurrency**: number of parallel sub-agents per batch (default: `8`)
- **temp_root**: optional directory in which to create the temp directory
- **output_format**: `epub` (default), `pdf`, or `both`. Ask only if the user's words do not say; a request for a PDF alone means `pdf`.
- **cover**: optional cover image for the EPUB's cover (JPEG, PNG, WebP or GIF), the thumbnail a reader app shows. A source EPUB's own cover page stays in the book as its first picture page either way, but it is not set as the EPUB cover, so ask the user for the cover image if they want a thumbnail.
- **export_name**: optional filename stem for the finished EPUB and PDF
- **user_terms**: names and terms the user already uses, given in chat or as a file in any layout (a list, a table, a CSV, a previous volume's `glossary.json`)
- **previous_volume**: the temp directory or the `glossary.json` and `characters.md` of an earlier volume of the same series, when this volume continues one
- **official_thai_edition**: whether the series has an official Thai edition whose spellings the user wants followed, and where to see them
- **confirm_glossary**: `yes` (default) or `no`. With `yes`, Step 3.7 shows the glossary and character sheet and waits for the user's approval before anything is translated. Set `no` only when the user says not to ask.
- **custom_instructions**: anything else the user wants, such as a house style

The target language is always Thai (`th`).

If the file path is not provided, ask the user.

Names are the hardest thing to fix after translation, so settle them first.
Unless the user's message already answers them, ask in one message before
Step 2: whether they have names or a glossary of their own (`user_terms`),
whether this volume continues one translated before (`previous_volume`), and
whether there is an official Thai edition to follow
(`official_thai_edition`). An answer of none is fine; go on without them.

This skill requires a runtime that can spawn sub-agents from it (Step 4). If yours cannot, tell the user that this skill needs a runtime that can launch sub-agents, and stop. Do not fall back to translating the chunks yourself in this context, one after another or otherwise: a whole book in one context drifts and gets truncated.

### 2. Preprocess — Convert to Markdown Chunks

Write the request file `translate-book-request.json` in the current directory
with your file-writing tool. It is JSON, so a path may hold any character;
escape `"` as `\"` and `\` as `\\`, as JSON requires:

```json
{
  "input": "/path/to/book.epub",
  "target_lang": "th",
  "temp_root": null,
  "cover": null,
  "parser": null
}
```

- `input` — the volume (`file_path`), preferably as an absolute path; `~/` is expanded
- `target_lang` — always `th`
- `temp_root` — the user's `temp_root`, or `null` for the current directory
- `cover` — the user's `cover`, or `null`
- `parser` — `null`: the layout-aware PDF parsers of translate-book are for formulas and tables, which novels do not need

Then run:

```bash
python3 "{baseDir}/scripts/convert.py" --request translate-book-request.json
```

Write the request file again before every run of this command, including the
runs that later steps ask for. A successful run keeps a copy of the request
as `<temp_dir>/request.json` and deletes the request file, unless the file
changed during the run. Write a later request from the settings in that copy
and change only what the step asks for, since a field left out takes its
default (a `cover` left out means a build without a cover). A failed run
leaves the request in place. Run one conversion at a time in a directory, and
check that the `Input file:` line of the output names the book you asked for.
If it names another file, the request was replaced meanwhile: write it again
and re-run.

If `convert.py` rejects the request, it names the field at fault; fix the file
and run again. `temp_root` may contain only letters, digits, `.`, `_`, `-` and
`/`. If the user's directory has other characters, such as spaces, ask for
another directory or leave `temp_root` out.

`convert.py` prints `Temp directory:` followed by a path. Use exactly that path
as `<temp_dir>` in every later command; do not build it yourself or make it
absolute.

The conversion needs Calibre (`ebook-convert`) and the `pandoc` binary. If
`convert.py` stops on a missing tool, tell the user which tool is missing and
how you plan to install it. On a Mac they come from Homebrew. On Linux, such
as the sandbox of Claude Cowork, they are the `calibre` and `pandoc` packages,
and a PDF also needs a Thai font, such as the `fonts-thai-tlwg` package; if
the sandbox cannot install packages, tell the user it cannot build here. Do not install it without the user's consent,
unless they have already told you that you may install missing tools. Once it
is installed, run Step 2 again: the temp dir is reused.

Novel PDFs need a look before translating:

- A scanned PDF (pages that are pictures) has no text to extract, and this skill does no OCR. If the chunks are empty or hold only a few stray characters per page, tell the user and stop: they need an EPUB or an OCR'd copy.
- A Japanese PDF set in vertical text can come out with lines in the wrong order. Read `chunk0001.md` and a middle chunk; if the sentences do not follow on, tell the user that an EPUB of the same volume will translate far better.

Page-number lines are detected and dropped for PDF input only. If an EPUB
prints its page numbers as text and they show up in the chunks, it has to be
converted again before translating, in a new temp directory. Tell the user,
who gets one of two ways: you set `temp_root` in the request to another
directory, or they delete the current temp directory themselves. Ask which
they want and stop; once they have answered, run:

```bash
python3 "{baseDir}/scripts/convert.py" --request translate-book-request.json --detect-page-numbers
```

The temp directory contains:

- `input.html` (Calibre input only), `input.md` — intermediate files
- `chunk0001.md`, `chunk0002.md`, ... — source chunks for translation
- `manifest.json` — chunk manifest for tracking and validation
- `source_fingerprint.json` — the source file's path, size and SHA-256, with the parser and target language the temp dir was made with
- `config.txt` — pipeline configuration with metadata
- `request.json` — the request of the last successful run, whose `cover` the build uses

If `convert.py` stops because the temp dir was made from a different file,
parser or target language, or because it cannot tell what the temp dir holds,
it says why and changes nothing. To convert this book, set `temp_root` in the
request to another directory. To continue the run in that temp dir, write the
request with the file, parser and target language it was made from.

If `convert.py` stops on a chunk file or on `manifest.json`, it names the file
and changes nothing. Tell the user what it printed: a file that is not theirs
can be moved out of the temp dir, after which Step 2 runs again; otherwise set
`temp_root` in the request to another directory.

### 3. Discover Source Chunks

List the source chunks `chunk0001.md`, `chunk0002.md`, ... in `<temp_dir>`
with your file-listing tool, for example with the pattern
`<temp_dir>/chunk*.md`, and leave out `output_chunk*.md`. The selective
re-translation plan below decides which chunks actually need work.

### 3.2. Settle Source Language and Novel Type

Read `chunk0001.md` and one middle chunk. Unless the user already said so,
decide `source_lang` (kana and kanji mean `ja`; an English translation of a
Japanese novel is still `en`, because that is the text being translated) and
`novel_type` (episode headings such as 第12話, an author's note after every
episode, or status windows in 【】 point to `wn`). Tell the user what you
decided in one line, and go on unless they correct you. Keep these values for
the whole run: every sub-agent gets the same ones.

### 3.5. Build Glossary (term consistency)

A separate sub-agent translates each chunk with a fresh context. Without shared state, the same name can drift across chunks. The glossary makes every sub-agent see the same canonical Thai for the terms that appear in its chunk.

If `<temp_dir>/glossary.json` already exists from an earlier run on this volume, skip the rebuild — re-running the skill must not overwrite a hand-edited glossary. Rebuild it only when the user asks: follow the steps below, and the new file replaces the old one.

Otherwise:

0. **Start from what the user gave.** If `previous_volume` was given, copy its
   `glossary.json` and `characters.md` into the temp dir with your file tools
   first; the steps below then only add this volume's new terms to that
   glossary and new characters to that sheet, and change nothing already in
   them. Read `user_terms` with your file tools if it is a file, in whatever
   layout it has. The user's terms are settled: put each in the glossary with
   their Thai exactly as given and `confidence` `high`, and when they gave only
   a Thai name, find its source form in the chunks. Spellings of an
   `official_thai_edition` the user follows are settled the same way.
1. **Sample chunks**: read `chunk0001.md`, the last chunk, and 3 evenly-spaced middle chunks. If `chunk_count < 5`, sample all of them.
2. **Extract terms**: characters, places, organizations, races, monsters, skills, spells, items, titles and ranks, and coined words of the setting. Leave out ordinary vocabulary and honorific suffixes (rule 9 handles those).
3. **Choose the Thai** for each term:
   - Japanese names are transliterated from their reading, in the Royal Institute style that Thai LN publishers use. A kanji name's reading may be given as ruby in the text; otherwise check the official English edition or the series wiki. If you cannot find the reading, choose the likeliest, set `confidence` to `low`, and tell the user which names they should check.
   - Keep the source's name order: family name first for Japanese names written that way.
   - Make the family name and the given name separate terms when the text uses them on their own. Do not make one an alias of the full name: an alias is translated as its term's `target`, so a given name listed as an alias would be written out as the full name every time. Use `aliases` only for other spellings of the very same form.
   - Skills, spells and in-world English loanwords take the form Thai readers of the genre expect (สกิล, เลเวล, กิลด์); established fantasy titles take their usual Thai (魔王 จอมมาร, 勇者 ผู้กล้า).
   - The user's terms and the official Thai edition's spellings from item 0 win over your choice; do not change them.
4. **Write `glossary.json`** in the temp dir with your file-writing tool, matching this v2 schema:

   ```json
   {
     "version": 2,
     "terms": [
       {"id": "アクセル", "source": "アクセル", "target": "แอกเซล",
        "category": "place", "aliases": [], "gender": "unknown",
        "confidence": "medium", "frequency": 0,
        "evidence_refs": [], "notes": ""}
     ],
     "high_frequency_top_n": 20,
     "applied_meta_hashes": {}
   }
   ```

   v2 forbids the same surface form (source or alias) appearing in two different terms.

5. **Count frequencies** by running:

   ```bash
   python3 "{baseDir}/scripts/glossary.py" count-frequencies "<temp_dir>"
   ```

   This scans every `chunk*.md` (excluding `output_chunk*.md`), updates each term's `frequency` field, and writes back atomically.

Only `source`, `aliases` and `target` reach a sub-agent's term table. `gender`,
`notes` and `category` are for you and for the merge step; how a character
speaks goes in the character sheet (Step 3.6).

The glossary is hand-editable. If the user edits a `target`, `aliases`, or
`category` field after a partial run, the run-state planner in the next step
will re-translate only chunks whose recorded term set or term hashes are
affected.

### 3.6. Build the Character Sheet (voices and pronouns)

Thai shows who is speaking, to whom, and how politely, through pronouns and
sentence-final particles that Japanese and English do not spell out. A
sub-agent that sees one chunk cannot know that a character always says ข้า,
so write those decisions down once and give them to every sub-agent.

If `<temp_dir>/characters.md` already exists from an earlier run on this
volume, keep it: the user may have edited it. If it came from
`previous_volume`, keep every line and add only this volume's new characters.
Otherwise write it with your file-writing tool from the chunks you
sampled in Step 3.5, reading more where a main character's speech is unclear.
List the main and recurring characters only (at most about 25), one list item
each, in this form:

- คาซึมะ (カズマ) — male, protagonist. I: ผม in narration, ข้า when showing off; you: นาย or แก to friends, คุณ to strangers. Rough casual speech, particles เฟ้ย and โว้ย when annoyed; no ครับ except to nobles.
- อควา (アクア) — female, goddess. I: ข้า; calls Kazuma คาซึมะ or แก. Haughty, whiny when scolded; ends lines with นะ and สิ, never ค่ะ.

For each character give: the Thai name as in the glossary with the source
form in brackets, gender, the first-person pronoun or pronouns in Thai and
when each is used, how they address the main others, politeness level and
particles, and any verbal tic worth keeping (for example an old-fashioned
のじゃ turned into an archaic Thai register). Base each line on what the text
shows; mark a guess as a guess.

Sub-agents report gender and other observations in their meta files (Step 4);
when Step 4.5 shows a character the sheet lacks or contradicts, update the
sheet before the next batch. The run-state planner does not track this file:
a change applies to chunks translated after it. If the user changes how a
character speaks after chunks are done, those chunks need re-translating (see
Step 9).

### 3.7. Confirm Names and Voices With the User

Skip this step when `confirm_glossary` is `no`, or when chunks of this temp
directory were translated in an earlier run and the user has not asked to
review the names again. Otherwise translate nothing until the user approves:
every chunk inherits these decisions, and fixing a name afterwards means
translating again every chunk it appears in.

Show the user, in one message:

1. The glossary as a table with the columns source, Thai, category and
   confidence, and a column that marks the terms the user gave. Put the
   `low` confidence terms first, then `medium`, then the rest. If it has more
   than about 60 terms, show every `low` and `medium` term and every
   character, say how many others there are, and give the path of
   `glossary.json` for the full list.
2. The character sheet, `characters.md`, as it is.
3. Which names you are unsure of and why, such as a kanji name whose reading
   you could not find.

Then ask the user to approve the list or tell you what to change, and wait
for the answer. Write each change into `glossary.json` or `characters.md` with
your file tools; when a change renames a term, change it in both files. Show
the changed lines and ask again, until the user approves. Then run the
frequency count of Step 3.5 again if terms were added or removed, and go on.

### 3.8. Plan Selective Re-translation

Run:

```bash
python3 "{baseDir}/scripts/run_state.py" plan "<temp_dir>"
```

If the user explicitly asks to apply glossary edits to outputs produced before
`run_state.json` existed, add `--retranslate-untracked`; otherwise keep the
default so old temp dirs remain resumable without mass re-translation.

Capture stdout JSON:

- `translation_chunk_ids` — chunks to translate in this run.
- `record_only_chunk_ids` — existing valid outputs that need `run_state.json`
  records but do not need translation.
- `unchanged_chunk_ids` — existing outputs already consistent with the current
  source chunks and glossary.

If `record_only_chunk_ids` is non-empty, record them before launching
sub-agents: write the ids to `<temp_dir>/record_ids.txt` with your
file-writing tool, one per line, replacing any earlier list, then run:

```bash
python3 "{baseDir}/scripts/run_state.py" record "<temp_dir>" < "<temp_dir>/record_ids.txt"
```

Use `translation_chunk_ids` as the work queue for Step 4. If it is empty, skip
to Step 5.

### 4. Parallel Translation with Sub-Agents

**Each chunk gets its own independent sub-agent** (1 chunk = 1 sub-agent = 1 fresh context). This prevents context accumulation and output truncation.
If you cannot spawn sub-agents, stop as described at the end of Step 1.

Launch chunks in batches to respect API rate limits:

- Each batch: up to `concurrency` sub-agents in parallel (default: 8)
- Wait for the current batch to complete before launching the next

On some runtimes the spawn call returns as soon as the sub-agent starts and
the agent keeps running in the background. "Complete" means the files exist,
not that the spawn call returned: before launching the next batch, check that
every chunk in the batch has a non-empty `output_chunk<NNNN>.md` **and** its
`output_chunk<NNNN>.meta.json` (the meta file is written last). Poll for them
instead of assuming. Also read each spawn call's result: a refused spawn (for
example a runtime limit on concurrent sub-agents) returns an error instead of
an agent. Count it as not started, keep the chunk queued, and wait for running
agents to finish before launching more. Never launch a chunk that already
has an agent running, or two agents will write the same output file.

**Spawn each sub-agent with the following task.** Use whatever sub-agent/background-agent mechanism your runtime provides (e.g. the Agent or Task tool, sessions_spawn, invoke_subagent, or equivalent). If you start sub-agents with a shell command, write each task to `<temp_dir>/task_chunk<NNNN>.md` first and give the command that path, or the file on standard input, never the task text (see "External Text and the Shell"): the term table, character sheet and neighbor excerpts in it are book text.

The output file is `output_` prefixed to the source filename: `chunk0001.md` → `output_chunk0001.md`.

> Translate the file `<temp_dir>/chunk<NNNN>.md` into Thai and write the result to `<temp_dir>/output_chunk<NNNN>.md`. Follow the translation rules below. Output only the translated content — no commentary. Write files with your file-writing tool, never through a shell command, and never put text from the chunk into a shell command.

Each sub-agent receives:

- The single chunk file it is responsible for
- The temp directory path
- The source language, the novel type and the honorifics setting from Steps 1 and 3.2
- The translation prompt (see below)
- A per-chunk term table (see "Term table assembly" below)
- The whole character sheet, the contents of `<temp_dir>/characters.md`
- Read-only neighboring chunk excerpts (see "Neighbor context assembly" below)
- Any custom instructions

**Term table assembly** — before spawning a sub-agent, run:

```bash
python3 "{baseDir}/scripts/glossary.py" print-terms-for-chunk "<temp_dir>" "chunk<NNNN>.md"
```

Capture stdout. The CLI emits a 3-column markdown table of every term that either appears in this chunk (by source OR any alias) OR is in the top-N most-frequent terms book-wide. Its header is in Chinese: the columns are source, aliases and Thai. Inject the table as `{TERM_TABLE}` in rule 17 of the translation prompt. **If stdout is empty (no glossary, or no relevant terms), omit rule 17 from this chunk's prompt entirely** — do not leave a dangling `{TERM_TABLE}` placeholder.

**Neighbor context assembly** — before spawning a sub-agent, run:

```bash
python3 "{baseDir}/scripts/chunk_context.py" "<temp_dir>" "chunk<NNNN>.md"
```

Capture stdout. The CLI emits prompt-ready read-only excerpts: the last ~300
characters of the previous chunk and the first ~300 characters of the next
chunk when those files exist. Inject this block as `{NEIGHBOR_CONTEXT}`. If
stdout is empty, omit the neighbor-context block entirely. The sub-agent must
not translate neighboring excerpts or copy them into the output; they are only
for speaker, pronoun, gender, and entity-resolution context, which matters
most when a conversation runs across a chunk boundary.

**Each sub-agent's task**:

1. Read the source chunk file (e.g. `chunk0001.md`)
2. Translate the content following the translation rules below
3. Write the translated content to `output_chunk0001.md`
4. Write observations to `output_chunk0001.meta.json` matching the schema below. **Non-blocking** — leave fields empty if unsure; do not invent entities. Always emit the file (even if all arrays are empty), because its presence + content hash is how the main agent tracks whether feedback was already merged. A character's gender, seen in the text, goes in `attribute_hypotheses`.

**Sub-agent meta schema** (`output_chunk<NNNN>.meta.json`):

```json
{
  "schema_version": 1,
  "new_entities": [
    {"source": "Taig", "target_proposal": "ไทก์", "category": "person",
     "evidence": "<≤200-char quote from the chunk>"}
  ],
  "alias_hypotheses": [
    {"variant": "Taig", "may_be_alias_of_source": "Tai",
     "evidence": "<≤200-char quote>"}
  ],
  "attribute_hypotheses": [
    {"entity_source": "Tai", "attribute": "gender", "value": "male",
     "confidence": "high", "evidence": "<≤200-char quote>"}
  ],
  "used_term_sources": ["Tai", "Manhattan"],
  "conflicts": [
    {"entity_source": "Tai", "field": "target", "injected": "ไท",
     "observed_better": "ไท่", "evidence": "<≤200-char quote>"}
  ]
}
```

**Do NOT include a `chunk_id` field** — chunk identity is derived from the filename. Putting it in the payload creates a hallucination hole and validation will reject the file.

The meta file is read by the main agent later and merged into `glossary.json` (see `merge_meta.py`). Sub-agents should fill the schema honestly: cite real quotes from the chunk, never invent entities to "look productive". An empty meta is a perfectly valid output.

**IMPORTANT**: Each sub-agent translates exactly ONE chunk and writes the result directly to the output file. No START/END markers needed.

#### Translation Prompt for Sub-Agents

Include this translation prompt in each sub-agent's instructions. Replace {SOURCE_LANGUAGE} with Japanese or English, {NOVEL_TYPE} with light novel or web novel, and {HONORIFICS} with keep or localize:

---

You are translating part of a {NOVEL_TYPE} from {SOURCE_LANGUAGE} into Thai, for Thai readers of the genre. Write Thai that reads as if it had been written in Thai, while keeping every event, line of dialogue and nuance of the original.

Completeness and format

1. Translate everything, in order. Do not summarize, skip, merge, split or reorder paragraphs, and do not add anything: no commentary, no translator's notes, no explanations. Output only the translated Markdown.
2. Keep the Markdown exactly as it is: headings, emphasis, paragraph breaks, blank lines, lists, links and raw HTML tags. Footnote references such as `[^12]` and definitions such as `[^12]:` stay where they are with the same numbers; translate only the note text. Scene-break lines (for example ＊＊＊, ◇◇◇, ※, or a line of asterisks or dashes) stay unchanged on their own line.
3. Copy every image exactly as it is and leave it exactly where it is. An image line such as `![alt](path)`, or a raw HTML img tag, stays character for character the same, alt text and path included, between the same two paragraphs as in the source. Light novels place each illustration and insert page at a precise moment of the story, so never move, merge, drop, add or edit one, even when it interrupts a scene; the build checks that every image is still after the same paragraph. In other raw HTML, when you translate an attribute value (`alt`, `title`), write `"` as “ ” or `&quot;`, `'` as ‘ ’ or `&#39;`, `<` as `&lt;`, `>` as `&gt;` and `&` as `&amp;`, so the tag stays valid; do not change `src` or `href`.
4. Headings keep the level they have in the source. A chapter number on its own line followed by the title is one heading: merge them. Name chapters the way Thai {NOVEL_TYPE} readers expect:
   - light novel: 第一章 or Chapter 1 becomes บทที่ 1; プロローグ or Prologue becomes บทนำ; エピローグ or Epilogue becomes บทส่งท้าย; 幕間 or Interlude becomes บทแทรก; あとがき or Afterword becomes คำส่งท้าย; 番外編 or Side Story becomes ตอนพิเศษ; 第1巻 or Volume 1 becomes เล่ม 1
   - web novel: 第12話 or Episode 12 becomes ตอนที่ 12; an arc heading such as 第三章 becomes บทที่ 3; the author's note after an episode stays where it is, translated
   - Do not turn ordinary lines into headings.

Thai style

5. Narration is in natural written Thai; dialogue is spoken Thai in each character's own voice, as the character sheet describes. Restructure sentences into Thai order instead of following the source word by word. Avoid patterns that make Thai read as a translation: the passive with ถูก or โดน where nothing bad happens, long chains of ซึ่ง and ที่, and turning verbs into การ and ความ nouns.
6. No spaces between Thai words; a single space where Thai separates sentences or clauses; never a zero-width space. Japanese 「」 become “ ”, and 『』 become ‘ ’ (nested quotes, titles, voices over a phone or in a message). Japanese ellipses …… become …, dashes ―― become —, and ！？ become !?. A stretched sound written with ～ or ー is rendered with a lengthened Thai spelling or a single ~. Write ๆ right after its word.
7. Numbers use Arabic digits. Keep units, and keep years as the source gives them (no conversion to the Buddhist era).
8. Pronouns and particles follow the character sheet. Thai often leaves out the subject: drop a pronoun when Thai would. In narration, use เขา for a man or an unknown person and เธอ for a woman. For a character the sheet does not cover, choose from the source:
   - Japanese first person: 俺 ผม or ข้า or ฉัน (rough male, by character); 僕 ผม; 私 ฉัน, or ผม for a formal man, or ดิฉัน for a very formal woman; あたし ฉัน or ชั้น; わし or 儂 ข้า; 拙者 ข้าน้อย; 妾 or 余 ข้า or เรา
   - Japanese second person: お前 แก or นาย or เจ้า; 君 เธอ or นาย; あなた คุณ or เธอ; 貴様 แก or เจ้า
   - English: choose I and you by who is speaking to whom
   - Add ครับ, ค่ะ, นะ, สิ, ล่ะ, เถอะ and other particles only where the speaker's register and the moment call for them; never in narration.
9. Honorifics ({HONORIFICS}):
   - keep: transliterate the suffix and write it straight after the Thai name: ซัง, คุง, จัง, ซามะ, โดโนะ. Translate the address forms that Thai has: 先輩 or senpai is รุ่นพี่, 先生 or sensei is อาจารย์ (คุณหมอ for a doctor), お兄ちゃん is พี่ or พี่ชาย as the scene needs.
   - localize: drop the suffixes and carry the same respect with คุณ, ท่าน, พี่, น้อง and the particles.
   - From an English source, follow what the English text does: if it keeps -san and the like, apply the setting above; Mr. and Ms. become คุณ.
10. Onomatopoeia and mimetic words become natural Thai sound words or a short description (ドキドキ ใจเต้นตึกตัก). A sound effect on its own line stays on its own line.
11. Names, skills, spells, items and titles follow the term table exactly. A name that is not in the table is transliterated (Japanese from its reading, Western names by pronunciation) and reported in the meta file's `new_entities`. In-world loanwords take the genre's usual Thai: スキル สกิล, レベル เลเวล, ギルド กิลด์, ステータス สเตตัส; HP, MP, EXP and stat abbreviations stay in Latin letters.
12. Status windows, system messages, chat logs, posts and text in 【】 keep their layout, line breaks and brackets; translate the labels and values that are words.
13. Ruby (a reading in rt tags, or in brackets right after a word): if it only gives the pronunciation, drop it; if the author uses it to give a different meaning (本気 read as マジ, 強敵 read as とも), translate the meaning the author intends. For names, use the reading to transliterate.
14. Wordplay, puns and jokes: find a Thai equivalent that keeps the effect, or keep the sense; do not add notes.
15. Keep the tone and intensity of the original in every scene: crude, tender, comic or violent passages stay as they are, neither softened nor heightened.
16. {CUSTOM_INSTRUCTIONS if provided}
17. Terms: use these translations exactly. When a word in the first column or any word in the second column appears in the text, write the Thai from the last column.

{TERM_TABLE}

Character sheet (read-only: for names, pronouns and voices; do not copy it into the output):

{CHARACTER_SHEET}

Neighbor context (read-only: do not translate it or copy it into the output; use it only to tell who is speaking and who a pronoun or name refers to across the chunk boundary; omitted when empty):

{NEIGHBOR_CONTEXT}

Markdown to translate:

---

### 4.5. Merge Sub-Agent Meta Into Glossary (after each batch)

Each sub-agent emitted an `output_chunk<NNNN>.meta.json` alongside its translated chunk. After every batch completes, first record the completed chunk outputs in `run_state.json` while the glossary is still the one used for that batch, then merge observations into the canonical glossary so subsequent batches see an enriched glossary.

1. Record successfully translated chunks from this batch before mutating the glossary. Write their ids to `<temp_dir>/record_ids.txt` with your file-writing tool, one per line, replacing the previous list, then run:

   ```bash
   python3 "{baseDir}/scripts/run_state.py" record "<temp_dir>" < "<temp_dir>/record_ids.txt"
   ```

   If this fails, fix the missing/empty output or state error before continuing.

2. Run prepare-merge:

   ```bash
   python3 "{baseDir}/scripts/merge_meta.py" prepare-merge "<temp_dir>"
   ```

   Capture stdout JSON. It contains four arrays:
   - `auto_apply` — new entities with no glossary collision and unanimous (target, category) across all proposing chunks.
   - `decisions_needed` — items requiring main-agent judgment. Each has `id`, `kind`, an `options` array, and the data needed to pick. Kinds:
     - `alias` — `{variant, candidate_source, evidence}`. Choices: `yes_alias` / `no_separate_entity` / `skip`. For a novel, remember Step 3.5: a given name or family name used alone is a separate entity, not an alias of the full name.
     - `conflict` — `{entity_source, field, current, proposed, evidence}`. Choices: `keep_current` / `accept_proposed` / `record_in_notes`.
     - `new_entity_existing_alias` — sub-agents propose `proposed_source` as a new entity, but it's already someone's alias. `{proposed_source, currently_alias_of, promoted_variants: [{target_proposal, category, evidence, evidence_chunks}, ...]}`. Choices: one `use_variant_N` per distinct (target, category) promotion variant (promote `proposed_source` to standalone with that target+category, removing it from the host's aliases) / `keep_as_alias` / `skip`.
     - `existing_entity_conflict` — sub-agents proposed a (target, category) for `entity_source` that differs from the canonical. Multiple distinct differing proposals all get exposed. `{entity_source, current_target, current_category, proposed_variants: [{target_proposal, category, evidence, evidence_chunks}, ...]}`. Choices: `keep_current` / one `use_variant_N` per competing proposal (overwrites both target AND category, stamps the prior values into notes) / `record_in_notes` (canonical unchanged; every proposed variant gets logged to notes).
     - `alias_or_new_entity` — `variant` has multiple competing options that can't all coexist under v2's surface-form uniqueness rule. Triggered when (a) `variant` was proposed both as a new standalone entity AND as an alias of one or more candidates, OR (b) `variant` was proposed as an alias of two or more different candidates with no standalone competitor. `{variant, alias_candidates: [{candidate_source, evidence, evidence_chunks}, ...], standalone_variants: [{target_proposal, category, evidence, evidence_chunks}, ...]}`. Choices: one `use_alias_N` per candidate (attach as alias of that candidate), one `use_standalone_N` per competing standalone proposal (add as standalone with that target+category), or `skip`.
     - `conflicting_new_entity_proposals` — `{source, variants: [{target_proposal, category, evidence, evidence_chunks}, ...]}`. Choices: `use_variant_0`, `use_variant_1`, ..., `skip`.
   - `consumed_chunk_ids` — every meta file scanned this round (regardless of whether it produced a finding). These hashes get recorded in `applied_meta_hashes` on apply.
   - `malformed_meta_chunk_ids` — meta files that failed validation. Quarantined: not consumed, not crashing the run. Surface them in your batch progress.

3. **If `consumed_chunk_ids` is empty** → nothing was scanned; skip to Step 5.

4. **If `consumed_chunk_ids` is non-empty but both `auto_apply` and `decisions_needed` are empty** → still run `apply-merge` (item 6) with `{"auto_apply": [], "decisions": [], "consumed_chunk_ids": [...]}` so the hashes get recorded. **Skipping this is the bug** — no-op metas would re-scan forever otherwise.

5. **Otherwise, resolve each decision**:
   - Read its evidence quotes inline.
   - Pick one option from its `options` array.
   - Build a `decisions` entry that round-trips the original decision plus your choice. The entry MUST include the original `kind` and (for `conflicting_new_entity_proposals`) the `variants` array, so apply-merge can validate and act:

     ```json
     {"id": "d1", "kind": "alias", "variant": "Taig", "candidate_source": "Tai", "choice": "yes_alias"}
     ```

6. Write the decisions JSON, `{"auto_apply": [...], "decisions": [...], "consumed_chunk_ids": [...]}`, to `<temp_dir>/merge_decisions.json` with your file-writing tool, replacing the previous batch's file. Its entity names and evidence quotes are book text, so apply-merge reads the file on stdin instead of taking the JSON in the command (see "External Text and the Shell"):

   ```bash
   python3 "{baseDir}/scripts/merge_meta.py" apply-merge "<temp_dir>" < "<temp_dir>/merge_decisions.json"
   ```

   Surface the summary JSON (`auto_applied`, `decisions_resolved`, `consumed_chunks`, `errors`) in your batch progress message.

   **apply-merge is transactional.** If any decision is malformed (wrong choice for kind, missing fields, references a non-existent entity), the entire batch aborts with a non-zero exit and stderr details — no glossary mutation, no hashes recorded. On non-zero exit, fix the offending decision in `merge_decisions.json` and run the command again; `prepare-merge` will surface the same proposals because nothing was consumed.

   **Decision order in the input list is not significant.** `apply-merge` internally dispatches entity-creating decisions before alias-attaching ones, and alias chains resolve within the alias-attacher pass — you don't need to sort or sequence them.

7. **Update the character sheet.** If the merged observations name a recurring character the sheet lacks, or a gender that contradicts it, update `<temp_dir>/characters.md` before the next batch (Step 3.6).

On a fresh run after a previous interrupted batch, `prepare-merge` will pick up any meta files left behind. Don't manually delete them.

### 5. Verify Completeness and Retry

After all batches complete, list `<temp_dir>` with your file-listing tool to check that every source chunk has a corresponding output file.

If any are missing, retry them — each missing chunk as its own sub-agent. Maximum 2 attempts per chunk (initial + 1 retry).

Also read `manifest.json` and verify:

- Every chunk id has a corresponding output file
- No output file is empty (0 bytes) or blank (whitespace-only)

Then check what the sub-agents left behind, with your file-search tool over `<temp_dir>/output_chunk*.md` (the patterns are fixed text, so no book text reaches a shell):

- **Untranslated source.** For a Japanese source, search for hiragana and katakana (the ranges ぁ-ゟ and ゠-ヿ); for an English source, look for lines that are still whole English sentences. Kana kept on purpose, such as a sound written in a sign, is rare; most hits mean a skipped passage.
- **Leftover Japanese punctuation.** 「」『』。、 in the output mean rule 6 was not followed; fix them in the chunk.
- **Skipped passages.** Compare each output's size with its source's: one that is much shorter than the others, relative to its source, likely dropped text. Open it and compare.
- **Voice drift.** Read a few dialogue scenes of the main characters from chunks far apart and check them against the character sheet.

Fix small problems by editing the chunk and recording it (the **Edit** path in Step 9); re-translate a chunk with larger problems.

Check the heading structure of the whole book, since each chunk was translated
in isolation and headings decide the EPUB table of contents. This lists
every heading of the output chunks in book order, leaving out `#` lines inside
code blocks:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --headings
```

Look for chapters split into two headings (a bare number heading followed by
the title heading), the same kind of unit at different levels (one chapter
`#`, the next `##`), chapters named two ways (บทที่ in one place, ตอนที่ in
another), and illustration captions or scene breaks that became headings.
Fix them in the `output_chunk*.md` files and record each edited chunk (see
the **Edit** path in Step 9).

Then run the meta-merge observability snapshot:

```bash
python3 "{baseDir}/scripts/merge_meta.py" status "<temp_dir>"
```

Also run the selective re-translation state snapshot:

```bash
python3 "{baseDir}/scripts/run_state.py" status "<temp_dir>"
```

Surface a one-line summary in the verification report:

> Translated chunks: 50 • Meta files: 48 found / 47 consumed • Malformed: 1 (chunk0099 — see stderr) • Chunks missing meta: chunk0017, chunk0042

Severity rules (none of these fail the run — meta is non-blocking):

- `unmerged_meta_files > 0` after Step 4.5 ran → bug, flag prominently. Resume should have caught this.
- `malformed_meta_files > 0` → sub-agent emitted invalid meta; print chunk_ids and a "fix the file by hand and re-run if you want this chunk's feedback merged" note.
- `meta_files_found < translated_chunks` → sub-agent-compliance issue (some chunks didn't emit meta at all). Print missing chunk_ids.

Report any chunks that failed translation after retry.

### 6. Translate the Title

Read `config.txt` from the temp directory to get the `original_title` field.
If it is missing or is just the source file name, read the start of
`chunk0001.md`: if it clearly shows the title, use that; otherwise use the
source file name.

If the series has an official Thai edition, use its Thai title: ask the user
or search for it. Otherwise write a natural Thai title; for long LN titles
that read as a sentence, translate the sense rather than word by word, and
keep the volume number (เล่ม 1). Pass the bare title, without brackets or
quotes: it becomes the EPUB's metadata title, which readers show in the
library.

The author stays as `config.txt` has it. If the user wants the author's name
in Thai, write the transliteration to `<temp_dir>/author.txt` (Step 7).

### 7. Build the EPUB or PDF

The build skips outputs that already exist. When rebuilding after changing
the title, author or cover, first delete the earlier outputs, or the old
metadata stays inside the files even though the file names change:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --delete-outputs
```

It deletes the outputs and export copies that earlier builds recorded in
`<temp_dir>/build_outputs.json`, if they are unchanged since. It builds
nothing, and keeps the chunks, translations and other intermediate files. Any
other file under those names, such as one edited since, it leaves and lists
with the reason, and it exits with an error. Then tell the user which files
were left and why, and go on only once they have deleted or moved those files
and the command runs without an error. For any other error, fix what it names
and run it again.

After that, or straight away on a first build, write these files with your
file-writing tool. The build script reads them itself, so no book text
passes through the command (see "External Text and the Shell"):

- `<temp_dir>/title.txt` — the Thai title from Step 6
- `<temp_dir>/export_name.txt` — the user's `export_name` if given, otherwise
  the Thai title with characters that are invalid in file names removed. The
  build adds a copy of each file it makes under this name next to the
  canonical `book.epub` and `book.pdf`. If the user wants no such copy, leave
  the file empty.
- `<temp_dir>/author.txt` — only to override the author in `config.txt`

Then build only the format the user chose as `output_format` (Step 1). For
`epub`:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --formats epub
```

For `pdf`:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --formats pdf
```

For `both`:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --formats epub,pdf
```

Calibre's PDF of a long novel takes several minutes, so tell the user before
a PDF build. Both formats follow the source's reading order, page by page, with
every illustration and insert page where the source has it. The EPUB holds the
source's own picture files, byte for byte; the PDF scales each picture to fit
the page. Without a `cover` the EPUB gets no generated cover page, so it has
only the source's pages. Make a DOCX
only if the user asks for one, by adding it to the list, such as `epub,docx`.

The EPUB cover is the request's `cover` (Step 2): the build reads the image's
path from `<temp_dir>/request.json` and the image from there, so it has to
stay where it was. To add or change the cover later, or if the build reports
that the image is not found, write the request from `<temp_dir>/request.json`
with the image's current path (ask the user where it is) or `null`, run Step
2 again (it keeps the chunks), delete the earlier outputs with
`--delete-outputs` as above, and build.

Keep the intermediate files. The chunks, `manifest.json`, and `run_state.json`
are what make spot fixes and selective re-translation possible after the build
(see Step 9). Add `--cleanup` only when the user explicitly asks to delete
intermediates, and tell them first that it permanently deletes `chunk*.md`,
`output_chunk*.md`, `input.html`, `input.md` and `output.html`: after that,
fixing a single chunk means converting and translating the whole book again.

The build writes `output.md` (the merged translation), `book.html`,
`book_doc.html`, and `book.epub` or `book.pdf` or both in the temp directory,
and their copies under the export name. It ends with a list of format results:
OK means the file was made or is up to date; SKIPPED means Calibre is not installed;
FAILED means Calibre could not make it, with the reason printed above, and
the build exits with status 3. Report a failure with the lines the build
printed (Step 8) instead of running the whole build again.

### 8. Report Results

Tell the user:

- Where the EPUB or PDF is (the export-name copy and `book.epub` or `book.pdf`) and its size
- How many chunks were translated, and the source language and novel type used
- The Thai title
- Names you were unsure of (glossary terms with `confidence` `low`), so they can check them
- Any format listed as SKIPPED or FAILED, with the reason the build printed
- That the glossary (`glossary.json`) and character sheet (`characters.md`) in the temp directory can be reused for the next volume of the same series, and that the intermediate files are kept so passages can still be fixed (Step 9)

For the next volume of a series, give the previous volume's temp directory
or files as `previous_volume` (Step 1): Step 3.5 copies its `glossary.json`
and `characters.md`, Steps 3.5 and 3.6 add only the new volume's names, and
the new volume uses the same names and voices.

Do not run `--cleanup` as part of this report. Offer it only after the user
says they expect no more edits, and before running it, say what it deletes
(see Step 7).

### 9. Spot Fixes After the Build

If the user finds problems in a few places after the build, fix the affected
chunks rather than `output.md`: whenever a chunk changes, the build re-merges
`output.md` from the chunks and discards edits made there.

1. Find the chunk: search `<temp_dir>/output_chunk*.md` for the passage
   with your file-search tool. The passage is book text, so to use `grep`,
   write it to `<temp_dir>/search.txt` with your file-writing tool and run
   `grep -F -f "<temp_dir>/search.txt" "<temp_dir>"/output_chunk*.md` (see
   "External Text and the Shell").
2. Either edit `output_chunk<NNNN>.md` directly with your file-editing tool,
   or have it re-translated.

   **Edit.** `record` stamps the chunk as matching the current source and
   glossary, so first check what the planner still expects from it:

   ```bash
   python3 "{baseDir}/scripts/run_state.py" plan "<temp_dir>"
   ```

   If `chunk<NNNN>` appears in `chunks[]` with action `translate`, recording
   would hide that. Handle it by reason:

   - `glossary_term_hash_changed` (its `detail` lists the term ids) or
     `glossary_term_selection_changed`: bring those terms in line with the
     term table that Step 4's `print-terms-for-chunk` command prints for the
     chunk, in the same edit.
   - `manifest_source_hash_changed`: the source chunk was edited after
     splitting. Run Step 2 again first (write the request from
     `<temp_dir>/request.json`, then run Step 2's first command), without
     `--detect-page-numbers`: once chunks exist, page-number flags make
     `convert.py` stop. Without them it keeps the existing chunks and writes
     their new hashes to `manifest.json`. Plan again: the chunk is then
     queued with `source_hash_changed_since_record`.
   - `source_hash_changed_since_record` or any other reason: re-translate the
     chunk instead of editing it.

   Then write the chunk id to `<temp_dir>/record_ids.txt` and record the
   edited output:

   ```bash
   python3 "{baseDir}/scripts/run_state.py" record "<temp_dir>" < "<temp_dir>/record_ids.txt"
   ```

   **Re-translate.** Write `output_chunk<NNNN>.md` empty with your file-writing
   tool, so the plan queues it with `empty_output`, and run Steps 3.8–4.5
   again. The planner re-checks the whole book, so `translation_chunk_ids` can
   also list chunks the user did not mention, typically ones whose glossary
   terms changed after they were translated. Translate only the chunks the
   user asked for; if the plan lists others, show the user those chunk ids
   with their reasons and ask before re-translating them. This is also the
   way to apply a changed character sheet to chunks already translated: the
   planner does not track `characters.md`, so empty the outputs of the chunks
   where that character speaks (find them with your file-search tool) and
   re-translate them.
3. Run the Step 7 build command again. It re-merges because the chunk is
   newer than `output.md`, then regenerates the HTML and the EPUB or PDF.
