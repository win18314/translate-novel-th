# translate-novel-th

แปลไลท์โนเวล (LN) และเว็บโนเวล (WN) จากภาษาญี่ปุ่นหรืออังกฤษเป็นภาษาไทย แล้วส่งออกเป็น EPUB, PDF หรือทั้งสองแบบ

*An Agent Skill that translates Japanese or English light novels and web novels into natural Thai and builds a Thai EPUB and/or PDF, keeping the source's page order and illustrations.*

## ทำอะไรได้บ้าง

- รับไฟล์ EPUB (ได้ผลดีที่สุด), PDF หรือ Markdown
- แบ่งเล่มเป็นส่วนย่อย แล้วให้ sub-agent แปลพร้อมกันครั้งละ 8 ตัว ทุกตัวใช้ **อภิธานศัพท์** (ชื่อคน ชื่อสถานที่ ศัพท์เฉพาะ) และ **character sheet** (สรรพนาม คำลงท้าย น้ำเสียงของแต่ละตัวละคร) ชุดเดียวกัน ชื่อและน้ำเสียงจึงไม่เพี้ยนระหว่างบท
- **ยืนยันชื่อก่อนแปล:**
  - ก่อนเริ่ม สกิลถามว่ามีรายชื่อหรือ glossary ของตัวเองไหม เป็นเล่มต่อของซีรีส์ไหม และมีฉบับแปลไทยที่อยากให้สะกดตามไหม
  - สร้าง glossary และ character sheet แล้วให้คุณตรวจ ชื่อที่ไม่มั่นใจจะขึ้นก่อน และจะยังไม่แปลจนกว่าคุณจะยืนยัน
  - ถ้าไม่อยากให้ถาม บอกได้ตั้งแต่ตอนสั่ง
- ทำตามธรรมเนียมนิยายแปลไทย:
  - ตั้งชื่อบทเป็น บทที่/ตอนที่/บทนำ/บทส่งท้าย
  - คงหรือแปลงคำต่อท้ายชื่อ (ซัง คุง จัง ซามะ)
  - แปลง 「」 เป็น “ ”
  - ดูแลคำเลียนเสียงและหน้าต่างสถานะ
- **ภาพประกอบอยู่ที่เดิม:** รูปปก ภาพสีหน้าเล่ม และภาพประกอบระหว่างเรื่องอยู่ตำแหน่งเดิมตามต้นฉบับ ไม่ถูกย้าย ตัด หรือตกแต่ง ไฟล์ภาพใน EPUB เป็นไฟล์เดียวกับต้นฉบับทุกไบต์ ถ้า sub-agent ย้ายรูป ตอน build จะหยุดและแจ้งว่าต้องแก้ส่วนไหน
- **ใช้ต่อทั้งซีรีส์:** นำ `glossary.json` และ `characters.md` ของเล่มก่อนไปใช้กับเล่มถัดไปได้

## สิ่งที่ต้องมี

| สิ่งที่ต้องมี | หมายเหตุ |
|---|---|
| macOS หรือ Linux | Windows ต้องใช้ผ่าน WSL (ดูหัวข้อ Windows ด้านล่าง) |
| Python 3.9 ขึ้นไป | |
| [Calibre](https://calibre-ebook.com/) | ใช้คำสั่ง `ebook-convert` อ่านไฟล์ต้นฉบับและสร้าง EPUB/PDF |
| [pandoc](https://pandoc.org/) | |
| ฟอนต์ไทย | ใช้ตอนสร้าง PDF บน Mac มี Thonburi อยู่แล้ว บน Linux ให้ติดตั้งแพ็กเกจ `fonts-thai-tlwg` |
| AI agent ที่รองรับ Agent Skills และสั่ง sub-agent ได้ | เช่น Claude Code, Claude Cowork, Codex, Cursor (ดูตารางด้านล่าง) |

ติดตั้งโปรแกรมที่ต้องใช้:

```bash
# macOS (Homebrew)
brew install pandoc
brew install --cask calibre

# Ubuntu / Debian / WSL
sudo apt update
sudo apt install -y python3 pandoc calibre fonts-thai-tlwg
```

## วิธีติดตั้งสกิล

### Claude Code

```bash
git clone https://github.com/win18314/translate-novel-th.git ~/.claude/skills/translate-novel-th
```

### แอป Claude และ Claude Cowork

1. ดาวน์โหลด `translate-novel-th.zip` จากหน้า [Releases](https://github.com/win18314/translate-novel-th/releases/latest)
2. เปิด claude.ai หรือแอป Claude แล้วไปที่ **Settings → Capabilities**
3. เปิด **Code execution and file creation**
4. ในส่วน **Skills** กด **Upload skill** แล้วเลือกไฟล์ zip

สกิลต้องสั่ง sub-agent ได้ ถ้าเรียกในแชตธรรมดาที่ไม่มี sub-agent สกิลจะแจ้งแล้วหยุด

### Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot และ agent อื่นที่รองรับ Agent Skills

```bash
npx skills add win18314/translate-novel-th
```

หรือติดตั้งเองด้วย git:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/win18314/translate-novel-th.git ~/.agents/skills/translate-novel-th
```

agent เหล่านี้อ่านสกิลจาก `~/.agents/skills/` ติดตั้งเสร็จแล้วให้เปิด agent ใหม่

### Windows (ผ่าน WSL)

สคริปต์ของสกิลไม่รองรับ Windows โดยตรง และจะหยุดทันทีถ้ารันบน Windows ให้ใช้ WSL แทน:

1. เปิด PowerShell แบบ Administrator แล้วรัน `wsl --install` จากนั้นรีสตาร์ทเครื่อง
2. เปิด Ubuntu แล้วติดตั้งโปรแกรมด้วยคำสั่ง `apt` ในหัวข้อ "สิ่งที่ต้องมี"
3. ติดตั้งและรัน AI agent **ภายใน WSL** เช่น Claude Code, Codex CLI หรือ Gemini CLI แล้ว clone สกิลตามวิธีด้านบน
4. ไฟล์บนไดรฟ์ Windows เปิดได้จาก WSL ที่ `/mnt/c/Users/<ชื่อผู้ใช้>/...`

## วิธีใช้

เรียกสกิลตรงๆ ด้วย `/translate-novel-th` (ใน Codex ใช้ `$translate-novel-th`) หรือพิมพ์บอกเป็นภาษาธรรมดาก็ได้ เช่น

> แปลไลท์โนเวลเล่มนี้เป็นไทย ~/Books/Tensei_Vol1.epub ส่งออกทั้ง EPUB และ PDF

ตัวเลือกที่บอกได้ (ทุกตัวมีค่าเริ่มต้น):
- รูปแบบไฟล์ที่ได้: EPUB, PDF หรือทั้งคู่
- ภาษาต้นฉบับ
- ประเภท: LN หรือ WN
- คำต่อท้ายชื่อ: คงไว้หรือแปลง
- ภาพปก
- ชื่อไฟล์
- คำสั่งพิเศษ เช่น ชื่อตัวละครที่อยากให้ใช้

ถ้าเป็นครั้งแรก ลองกับบทนำหรือบทแรกบทเดียวก่อนเพื่อดูสำนวน แล้วค่อยแปลทั้งเล่ม

## สถานะการรองรับ

| Agent | สถานะ |
|---|---|
| Claude Code (macOS) | ทดสอบแล้ว: ชุดทดสอบทั้งหมด และ build EPUB/PDF จาก EPUB ตัวอย่างที่มีภาพประกอบ |
| Claude Cowork / แอป Claude | อัปโหลดได้ แต่ยังไม่ได้ทดสอบว่าติดตั้ง Calibre ใน sandbox ได้หรือไม่ |
| Codex, Cursor | translate-book ต้นทางทดสอบแล้ว แต่ยังไม่ได้ทดสอบกับ fork นี้ |
| Gemini CLI, OpenCode, GitHub Copilot, Antigravity | ติดตั้งได้ ยังไม่ได้ทดสอบ |
| ChatGPT, Gemini แบบแชตบนเว็บ | ไม่น่าจะใช้ได้ เพราะไม่มี sub-agent และไม่มีเครื่องให้รัน Calibre |

## รันชุดทดสอบ

```bash
cd ~/.claude/skills/translate-novel-th   # หรือโฟลเดอร์ที่ติดตั้งไว้
python3 -m unittest discover -s tests -t .
```

## เครดิต

Fork มาจาก [deusyu/translate-book](https://github.com/deusyu/translate-book) (MIT License) สคริปต์หลักเกือบทั้งหมดมาจากโปรเจกต์ต้นทาง สิ่งที่ fork นี้เพิ่มคือ:
- การตั้งค่าภาษาไทย ฟอนต์ไทย และ id หัวข้อภาษาไทย
- ตัวเลือก `--formats`
- การดูแลภาพประกอบ: ภาพเต็มหน้าที่ห่อด้วย SVG, ตรวจตำแหน่งภาพ, ไม่ใส่คำบรรยายใต้ภาพ, ไม่สร้างหน้าปกเอง, ไม่ตกแต่งภาพ
- prompt ของ sub-agent และ character sheet สำหรับนิยาย

สัญญาอนุญาต: MIT ดูไฟล์ [LICENSE](LICENSE)
