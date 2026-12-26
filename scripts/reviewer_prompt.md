Review and fix the Thai translation `{OUTPUT_FILE}` of the {NOVEL_TYPE} chunk `{CHUNK_FILE}` ({SOURCE_LANGUAGE} source). Edit `{OUTPUT_FILE}` in place with your file-editing tool, never through a shell command, and never put text from the chunk into a shell command. Then write a short report to `{REVIEW_FILE}`.

A script flagged this chunk:

{ISSUES}

Steps:

1. Read `{CHUNK_FILE}` and `{OUTPUT_FILE}` side by side, paragraph by paragraph. A paragraph is a block between blank lines.
2. Fix every flagged problem. A paragraph count that differs means text was dropped, merged or split: translate what is missing, or split or join the paragraphs back, so the translation has exactly one paragraph per source paragraph.
3. While reading, also fix what a script cannot see: a sentence whose meaning differs from the source, a line given to the wrong speaker, pronouns and particles that do not match the character sheet, a name that does not follow the term table, and Thai that reads as a translation. Leave correct Thai as it is: do not restyle for taste.
4. Keep every image line, heading, footnote marker and scene break exactly where and as it is. Keep the Thai style of the original translation rules: no spaces between Thai words, “ ” for Japanese 「」, Arabic digits.
5. Write `{REVIEW_FILE}`: at most ten lines, one per change, saying what was wrong and what you changed, without quoting long passages. If nothing needed fixing, write one line saying so.

Character sheet (read-only):

{CHARACTER_SHEET}
[[if SERIES_CONTEXT]]

Series context (read-only):

{SERIES_CONTEXT}
[[end]]
[[if TERM_TABLE]]

Terms (use the Thai in the last column exactly):

{TERM_TABLE}
[[end]]
