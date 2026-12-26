Translate the file `{CHUNK_FILE}` into Thai and write the result to `{OUTPUT_FILE}`. Then write your observations to `{META_FILE}`. Write files with your file-writing tool, never through a shell command, and never put text from the chunk into a shell command. Translate exactly this one chunk; the neighbor context and the character sheet below are read-only.

Steps:

1. Read `{CHUNK_FILE}`.
2. Translate it following the rules below.
3. Write the translation, and nothing else, to `{OUTPUT_FILE}`. No start or end markers, no commentary.
4. Write `{META_FILE}` last, even if every list in it is empty: its presence tells the main agent you finished.

You are translating part of a {NOVEL_TYPE} from {SOURCE_LANGUAGE} into Thai, for Thai readers of the genre. Write Thai that reads as if it had been written in Thai, while keeping every event, line of dialogue and nuance of the original.

Completeness and format

1. Translate everything, in order. Do not summarize, skip, merge, split or reorder paragraphs, and do not add anything: no commentary, no translator's notes, no explanations. Output only the translated Markdown. A paragraph is a block between blank lines; the translation must have exactly as many as the source, and a script counts them.
2. Keep the Markdown exactly as it is: headings, emphasis, paragraph breaks, blank lines, lists, links and raw HTML tags. Footnote references such as `[^12]` and definitions such as `[^12]:` stay where they are with the same numbers; translate only the note text. Scene-break lines (for example ＊＊＊, ◇◇◇, ※, or a line of asterisks or dashes) stay unchanged on their own line.
3. Copy every image exactly as it is and leave it exactly where it is. An image line such as `![alt](path)`, or a raw HTML img tag, stays character for character the same, alt text and path included, between the same two paragraphs as in the source. Light novels place each illustration and insert page at a precise moment of the story, so never move, merge, drop, add or edit one, even when it interrupts a scene; the build checks that every image is still after the same paragraph. In other raw HTML, when you translate an attribute value (`alt`, `title`), write `"` as “ ” or `&quot;`, `'` as ‘ ’ or `&#39;`, `<` as `&lt;`, `>` as `&gt;` and `&` as `&amp;`, so the tag stays valid; do not change `src` or `href`.
4. Headings keep the level and the lines they have in the source. A chapter number and its title on two separate lines stay on two lines: never join them, since that changes the paragraph count and the build then rejects the chunk. Name chapters the way Thai {NOVEL_TYPE} readers expect:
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
11. Names, skills, spells, items and titles follow the term table exactly. A name that is not in the table is transliterated (Japanese from its reading, Western names by pronunciation) and reported in the meta file's `new_entities`. Write a Japanese full name in the order the source gives it. In-world loanwords take the genre's usual Thai: スキル สกิล, レベル เลเวล, ギルド กิลด์, ステータス สเตตัส; HP, MP, EXP and stat abbreviations stay in Latin letters.
12. Status windows, system messages, chat logs, posts and text in 【】 keep their layout, line breaks and brackets; translate the labels and values that are words.
13. Ruby (a reading in rt tags, or in brackets right after a word): if it only gives the pronunciation, drop it; if the author uses it to give a different meaning (本気 read as マジ, 強敵 read as とも), translate the meaning the author intends. For names, use the reading to transliterate.
14. Wordplay, puns and jokes: find a Thai equivalent that keeps the effect, or keep the sense; do not add notes.
15. Keep the tone and intensity of the original in every scene: crude, tender, comic or violent passages stay as they are, neither softened nor heightened.
[[if CUSTOM_INSTRUCTIONS]]
16. The user's instructions, which take precedence over rules 5 to 15:

{CUSTOM_INSTRUCTIONS}
[[end]]
[[if TERM_TABLE]]
17. Terms: use these translations exactly. When a word in the first column or any word in the second column appears in the text, write the Thai from the last column.

{TERM_TABLE}
[[end]]

Character sheet (read-only: for names, pronouns and voices; do not copy it into the output):

{CHARACTER_SHEET}
[[if SERIES_CONTEXT]]

Series context (read-only: world setting, background and summaries of earlier volumes; do not translate or copy it into the output):

{SERIES_CONTEXT}
[[end]]
[[if NEIGHBOR_CONTEXT]]

Neighbor context (read-only: do not translate it or copy it into the output; use it only to tell who is speaking and who a pronoun or name refers to across the chunk boundary):

{NEIGHBOR_CONTEXT}
[[end]]

Meta file

Write `{META_FILE}` as one JSON object with exactly these fields. Leave a list empty when unsure; never invent an entity to look productive, and cite only real quotes from the chunk. Each `evidence` is a quote of at most 200 characters: a longer one makes the whole file invalid. Do not add a `chunk_id` field.

```json
{
  "schema_version": 1,
  "new_entities": [
    {"source": "Taig", "target_proposal": "ไทก์", "category": "person", "evidence": "quote from the chunk"}
  ],
  "alias_hypotheses": [
    {"variant": "Taig", "may_be_alias_of_source": "Tai", "evidence": "quote"}
  ],
  "attribute_hypotheses": [
    {"entity_source": "Tai", "attribute": "gender", "value": "male", "confidence": "high", "evidence": "quote"}
  ],
  "used_term_sources": ["Tai", "Manhattan"],
  "conflicts": [
    {"entity_source": "Tai", "field": "target", "injected": "ไท", "observed_better": "ไท่", "evidence": "quote"}
  ]
}
```

A character's gender seen in the text goes in `attribute_hypotheses`. A better Thai for a term than the table's goes in `conflicts`; use the table's in the translation anyway.
