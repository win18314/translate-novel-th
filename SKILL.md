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
- **honorifics**: `keep` (default) or `localize`. See rule 9 of the translation prompt in `{baseDir}/scripts/translator_prompt.md`.
- **concurrency**: number of parallel sub-agents per batch (default: `8`)
- **translator_mode**: `standard` (default) or `quality`. It picks the model the translating sub-agents run on (Step 4): `standard` is the runtime's balanced model at medium effort (Sonnet in Claude Code), good literary Thai at about half the cost; `quality` is its strongest model at medium effort (Opus in Claude Code), for a volume the user cares most about. The user picks it with the question below, or by writing the word in the request, such as a slash command followed by quality and the file.
- **review**: `off` (default) or `on`. With `on`, every chunk the checks of Step 4.5 flag goes to a reviewer sub-agent on the runtime's strongest model at high effort (Opus in Claude Code), which fixes it in place. With `off`, a flagged chunk is translated again or fixed by you. The user picks it with the question below.
- **chunks_wanted**: the whole volume (default), or the part the user asked for, such as the prologue and the first chapter. A part is translated and built as a preview (Steps 3.8 and 7) and can be finished later in the same temp directory.
- **temp_root**: optional directory in which to create the temp directory
- **output_format**: `epub` (default), `pdf`, or `both`. Ask only if the user's words do not say; a request for a PDF alone means `pdf`.
- **cover**: optional cover image for the EPUB's cover (JPEG, PNG, WebP or GIF), the thumbnail a reader app shows. Without one, a source EPUB's own cover image is used: Step 2 saves the image the EPUB declares as its cover to `<temp_dir>/source_cover.jpg` (or the image's own extension), and the build takes it. Ask for a cover only for a PDF or Markdown source, or when the EPUB declares none.
- **export_name**: optional filename stem for the finished EPUB and PDF
- **user_terms**: names and terms the user already uses, given in chat or as a file in any layout (a list, a table, a CSV, a previous volume's `glossary.json`)
- **previous_volume**: the temp directory or the `glossary.json`, `characters.md`, and optional `context.md` of an earlier volume of the same series, when this volume continues one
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

In the same message, unless the request already says, ask which
`translator_mode` and `review` to use: the user expects to choose them. If
your runtime has a question tool that shows options, such as
`AskUserQuestion` in Claude Code, ask these two with it:

- Translator: `standard` (recommended: the balanced model, Sonnet in Claude Code, medium effort, about half the cost) or `quality` (the strongest model, Opus in Claude Code, medium effort, for a volume the user cares most about)
- Review of flagged chunks: `off` (recommended: the scripts' checks only) or `on` (the strongest model at high effort fixes each chunk the checks flag)

Otherwise list the options in your message. If the user does not answer
them, use `standard` and `off`.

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

Running page markers, such as a bold Page 14 at the start of a line that a
book made from a PDF prints at every page break, are dropped for every
format, with any footer text that repeats after them, and a paragraph the
page break cut is joined again. Standalone page-number lines are detected
and dropped for PDF input only. If an EPUB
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

Write them, with `honorifics`, `translator_mode` and `review` from Step 1, to
`<temp_dir>/translation_settings.json` with your file-writing tool. The task
files of Step 4 are made from it:

```json
{
  "source_lang": "ja",
  "novel_type": "ln",
  "honorifics": "keep",
  "translator_mode": "standard",
  "review": "off"
}
```

If the user gave `custom_instructions`, write them to
`<temp_dir>/custom_instructions.md`; every sub-agent gets them as rule 16.

### 3.5. Build Glossary (term consistency)

A separate sub-agent translates each chunk with a fresh context. Without shared state, the same name can drift across chunks. The glossary makes every sub-agent see the same canonical Thai for the terms that appear in its chunk.

If `<temp_dir>/glossary.json` already exists from an earlier run on this volume, skip the rebuild — re-running the skill must not overwrite a hand-edited glossary. Rebuild it only when the user asks: follow the steps below, and the new file replaces the old one.

Otherwise:

0. **Start from what the user gave.** If `previous_volume` was given, copy its
   `glossary.json`, `characters.md`, and (if present) `context.md` into the temp
   dir with your file tools first; the steps below then only add this volume's
   new terms to that glossary and new characters to that sheet, and change
   nothing already in them. Read `user_terms` with your file tools if it is a file, in whatever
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

### 3.6.5. Optional Series Context (multi-volume continuity)

For a multi-volume series, sub-agents benefit from knowing the world setting
and what happened in earlier volumes without inflating the glossary. This file
is optional: skip it for a standalone volume unless the user provides
background notes or asks to track series context.

- If `<temp_dir>/context.md` already exists from an earlier run or was copied
  from `previous_volume`, keep it intact so sub-agents see the setting and
  earlier volume summaries. Do not add the current volume's summary until
  Step 8 (after translation), so earlier chunks are not biased by later twists.
- Otherwise, when translating volume 1 of a series the user plans to continue
  (or when the user supplies background notes), write a short `<temp_dir>/context.md`
  with your file-writing tool covering only the world setting, genre tone, and
  key premise (around 5 to 10 lines).
- Keep character pronouns, particles, and speech styles in `characters.md`
  only, and keep canonical names and terms in `glossary.json` only: do not
  duplicate them in `context.md`, so there is one source of truth for each.
- Keep `context.md` compact (about 5 to 10 lines per previous volume) because
  it is injected into every chunk's prompt. If a long series makes `context.md`
  grow large and you believe it should be trimmed or split into extra files,
  ask the user first before creating additional files.
- Like `characters.md`, the run-state planner does not track `context.md`: an
  edit applies to chunks translated after it.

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
3. The series context, `context.md`, if present.
4. Which names you are unsure of and why, such as a kanji name whose reading
   you could not find.

Then ask the user to approve the list or tell you what to change, and wait
for the answer. Write each change into `glossary.json`, `characters.md`, or
`context.md` with your file tools; when a change renames a term, change it in
each file where it appears. Show the changed lines and ask again, until the
user approves. Then run the frequency count of Step 3.5 again if terms were
added or removed, and go on.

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

If `record_only_chunk_ids` is non-empty, check them before recording, since
a run cut short by a usage limit or a sleeping computer can leave outputs
that were never finished. Write the ids to `<temp_dir>/batch_ids.txt` with
your file-writing tool, one per line, replacing any earlier list, and run the
check of Step 4.5 on them. It writes the ones that pass to
`<temp_dir>/record_ids.txt`; add the ones that fail to the work queue below.
Then, unless `record_ids.txt` is empty, run:

```bash
python3 "{baseDir}/scripts/run_state.py" record "<temp_dir>" < "<temp_dir>/record_ids.txt"
```

Use `translation_chunk_ids` as the work queue for Step 4. If `chunks_wanted`
is a part of the book, keep only the chunks of that part: search the source
chunks for heading lines with your file-search tool to find where it ends. If the queue is empty, skip to
Step 5.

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

**Write the task files of a batch.** Write the batch's chunk ids to
`<temp_dir>/batch_ids.txt` with your file-writing tool, one per line,
replacing the previous batch's list, then run:

```bash
python3 "{baseDir}/scripts/prepare_tasks.py" "<temp_dir>" < "<temp_dir>/batch_ids.txt"
```

It writes `<temp_dir>/task_chunk<NNNN>.md` for each chunk: the whole
translation prompt of `{baseDir}/scripts/translator_prompt.md` with the
settings of `translation_settings.json`, the chunk's term table from the
glossary, the character sheet, the optional series context (`context.md`), the
neighbor excerpts and the meta-file schema filled in. It prints JSON with a `tasks` list (`chunk_id`,
`task_file`, `tier`, `effort`, `claude_model`) and a `spawn_prompt`. If it stops because
`translation_settings.json` is missing or holds a bad value, write it as
Step 3.2 says and run again.

**Spawn one sub-agent per task** with the `spawn_prompt`, its
`task_file` filled in, as the sub-agent's whole instruction. Do not paste the
task file's contents into the spawn call: the sub-agent reads it, which keeps
book text out of your messages and saves the tokens of retyping the prompt for
every chunk. Give each sub-agent the model and effort the task asks for, as
far as your runtime allows (table below). Use whatever sub-agent mechanism your runtime
provides (the Agent or Task tool, sessions_spawn, invoke_subagent, or
equivalent); if you start sub-agents with a shell command, give the command
the task file's path, never its text (see "External Text and the Shell").

| `translator_mode` | Translating sub-agents | Reviewer (with `review` on) |
|---|---|---|
| `standard` | tier `mid`, medium effort | tier `top`, high effort |
| `quality` | tier `top`, medium effort | tier `top`, high effort |

A tier names a level of model, not a model, so the skill works the same on
every runtime:

- Claude Code: pass the task's `claude_model` (`sonnet` for `mid`, `opus` for `top`) and its `effort` to the Agent tool. These names always mean the newest model of that family.
- Another runtime that lets you choose a sub-agent's model: `mid` is its balanced everyday model and `top` its strongest, from the models the user has set up there. If it has reasoning effort levels, use the task's `effort`, or the nearest level it has.
- A runtime that cannot choose a sub-agent's model: use its default, and tell the user once, at the start, that `translator_mode` and the reviewer's model have no effect there.

Each sub-agent writes `output_chunk<NNNN>.md` and then
`output_chunk<NNNN>.meta.json`, its observations of new names, aliases,
genders and better translations, which Step 4.5 merges into the glossary.
The translation rules, the meta schema and the 200-character limit on each
quote live in `translator_prompt.md`; change a rule there, not in a task
file, since the next batch's task files are written afresh.

If the runtime stops sub-agents on a usage limit, or the computer sleeps,
some chunks end without their two files. Nothing is lost: once the user can
go on, run Step 4.5 for the chunks that finished, and the chunks still
missing come back in the next plan of Step 3.8. Never put two
agents on one chunk: resume the stopped agent or start a new one, not both.

### 4.5. Merge Sub-Agent Meta Into Glossary (after each batch)

Each sub-agent emitted an `output_chunk<NNNN>.meta.json` alongside its translated chunk. After every batch completes, first check the translations, then record the good ones in `run_state.json` while the glossary is still the one used for that batch, then merge observations into the canonical glossary so subsequent batches see an enriched glossary.

0. Check the batch. Sub-agents sometimes drop paragraphs, merge a heading with its subtitle or stop early, and only some of that breaks the build. Run, with `batch_ids.txt` still holding the batch:

   ```bash
   python3 "{baseDir}/scripts/check_chunks.py" "<temp_dir>" < "<temp_dir>/batch_ids.txt"
   ```

   It compares each translation with its source without a model and prints JSON. `failed` lists chunks with no translation, no meta file, or a paragraph count that differs from the source; `warnings` lists kana or English sentences left in the translation, Japanese punctuation, and glossary terms whose Thai is missing. It writes the chunks that did not fail to `<temp_dir>/record_ids.txt`. Record those first (item 1), since every check rewrites that file. What to do with the flagged chunks depends on `review`:

   - `off`: a failed chunk is translated again by a new sub-agent with the same task file, once; if it fails again, fix it yourself by comparing it with its source. Fix a warning yourself when it is small (a leftover word, a term), or translate the chunk again.
   - `on`: write the flagged chunk ids, failed and warned, to `<temp_dir>/batch_ids.txt` and run the review command below. Spawn one reviewer per task as in Step 4, with the model and effort its task asks for. Each fixes the translation in place and writes `review_chunk<NNNN>.txt`, a short list of what it changed; read these and mention anything notable in your progress message. Then check those chunks again with the command above.

   ```bash
   python3 "{baseDir}/scripts/prepare_tasks.py" "<temp_dir>" --review < "<temp_dir>/batch_ids.txt"
   ```

1. Record the chunks that passed, before mutating the glossary. Their ids are in `<temp_dir>/record_ids.txt`, written by the check; if it is empty, skip this item. Run:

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

When `chunks_wanted` is a part of the book, verify only that part: the other
chunks are not missing, just not translated yet. Run the checks below on
those chunks (with their ids in `batch_ids.txt` instead of `--all`) and skip
the ones about every chunk.

After all batches complete, list `<temp_dir>` with your file-listing tool to check that every source chunk has a corresponding output file.

If any are missing, retry them — each missing chunk as its own sub-agent. Maximum 2 attempts per chunk (initial + 1 retry).

Also read `manifest.json` and verify:

- Every chunk id has a corresponding output file
- No output file is empty (0 bytes) or blank (whitespace-only)

Then check every chunk once more, now that the glossary is complete:

```bash
python3 "{baseDir}/scripts/check_chunks.py" "<temp_dir>" --all
```

Handle what it flags as in Step 4.5. Kana kept on purpose, such as a sound written on a sign, is rare; most kana hits mean a skipped passage. A term warning can also mean the term was added to the glossary after the chunk was translated. The check cannot see voice drift: read a few dialogue scenes of the main characters from chunks far apart and compare them with the character sheet.

Fix small problems by editing the chunk and recording it (the **Edit** path in Step 9); re-translate a chunk with larger problems.

Check the heading structure of the whole book, since each chunk was translated
in isolation and headings decide the EPUB table of contents. This lists
every heading of the output chunks in book order, leaving out `#` lines inside
code blocks:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --headings
```

Look for the same kind of unit at different levels (one chapter `#`, the
next `##`), chapters named two ways (บทที่ in one place, ตอนที่ in another),
and illustration captions or scene breaks that became headings. A chapter
number and its title on two lines stay two lines, as in the source: joining
them changes the paragraph count, and the build then rejects the chunk.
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

**A part of the book.** When `chunks_wanted` is a part, or the user wants to
read a chapter before the rest is translated, build a preview instead: write
the ids of the chunks to build to `<temp_dir>/preview_ids.txt`, one per line,
in book order, then run the following, with the format list the user chose in
place of `epub`:

```bash
python3 "{baseDir}/scripts/merge_and_build.py" --temp-dir "<temp_dir>" --formats epub --preview < "<temp_dir>/preview_ids.txt"
```

It copies those chunks and their translations into `<temp_dir>/preview`,
builds there with every check of a full build, and leaves the full build's
files alone. The file is `<temp_dir>/preview/book.epub` (or `book.pdf`), with
the Thai title and the cover, and no export-name copy. The rest of the book
can be translated later in the same temp directory: Step 3.8 then queues only
the chunks still missing, and the full build runs as above.

Calibre's PDF of a long novel takes several minutes, so tell the user before
a PDF build. Both formats follow the source's reading order, page by page, with
every illustration and insert page where the source has it. The EPUB holds the
source's own picture files, byte for byte; the PDF scales each picture to fit
the page. Without a `cover` the EPUB gets no generated cover page, so it has
only the source's pages. Make a DOCX
only if the user asks for one, by adding it to the list, such as `epub,docx`.

The EPUB cover is the request's `cover` (Step 2): the build reads the image's
path from `<temp_dir>/request.json` and the image from there, so it has to
stay where it was. Without a `cover` in the request, the build uses
`<temp_dir>/source_cover.*`, the source EPUB's own cover, when Step 2 saved
one. If the user wants no cover at all, delete that file before building. To add or change the cover later, or if the build reports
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

When `<temp_dir>/context.md` exists (or when the user plans to translate later
volumes of the same series and wants series context), append a concise summary
of the finished volume (about 5 to 10 lines covering major events, character
relationship shifts, and unresolved threads) to `<temp_dir>/context.md` with
your file-editing tool. Skip this for a preview build or a standalone volume
without `context.md`.

Tell the user:

- Where the EPUB or PDF is (the export-name copy and `book.epub` or `book.pdf`) and its size
- How many chunks were translated, and the source language and novel type used
- The Thai title
- Names you were unsure of (glossary terms with `confidence` `low`), so they can check them
- Any format listed as SKIPPED or FAILED, with the reason the build printed
- That the glossary (`glossary.json`), character sheet (`characters.md`), and optional series context (`context.md`) in the temp directory can be reused for the next volume of the same series, and that the intermediate files are kept so passages can still be fixed (Step 9)

For the next volume of a series, give the previous volume's temp directory
or files as `previous_volume` (Step 1): Step 3.5 copies its `glossary.json`,
`characters.md`, and `context.md` (if present), Steps 3.5 and 3.6 add only the
new volume's names, and the new volume uses the same names, voices, and prior
volume context.

Do not run `--cleanup` as part of this report. Offer it only after the user
says they expect no more edits, and before running it, say what it deletes
(see Step 7).

### 9. Spot Fixes After the Build

If the user finds problems in a few places after the build, fix the affected
chunks rather than `output.md`: whenever a chunk changes, the build re-merges
`output.md` from the chunks and discards edits made there.

**A name or term spelled differently.** When the user changes how a name or
term is written in Thai, during the run or after the build, change it
everywhere with one command instead of editing files one by one. Write the
changes to `<temp_dir>/rename.json` with your file-writing tool, then run:

```bash
python3 "{baseDir}/scripts/glossary.py" rename "<temp_dir>" < "<temp_dir>/rename.json"
```

```json
{
  "renames": [
    {"old": "ซาระ สวาร์เนอร์", "new": "สาละ สุวรรณา"},
    {"old": "ซาระ", "new": "สาละ"}
  ]
}
```

It replaces each old spelling with the new one in the glossary's Thai,
`characters.md`, `context.md` (if present), and every translated chunk, longest
first, so a full name is replaced before a part of it. It reports how many replacements each file
got, and writes the chunks to record again to `<temp_dir>/record_ids.txt`;
record them with the `record` command below. Thai has no spaces between
words, so a short old spelling can also hit other words: give full names
where you can, and if a count looks too high, search the chunks for the new
spelling and check. When the series has other volumes in temp
directories of their own, run the same command for each, with that
directory as `<temp_dir>` and the same `rename.json` copied into it. Then
build again (Step 7).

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
     term table that `prepare_tasks.py` writes into the chunk's task file
     (Step 4), in the same edit.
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
