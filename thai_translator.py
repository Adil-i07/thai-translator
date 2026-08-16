#!/usr/bin/env python3
"""
Thai Translator — สไตล์ Google Translate สำหรับ Terminal บน macOS
====================================================================

ออกแบบมาสำหรับ Terminal.app / iTerm2 บน Mac โดยเฉพาะ (ใช้ pbcopy / pbpaste)

วิธีใช้งานหลัก
--------------
- วางข้อความด้วย Cmd+V              -> แปลทันที ไม่ต้องกด Enter
- Ctrl+E  พิมพ์เอง แล้วกด Enter      -> แปล
- Ctrl+D  คัดลอกคำแปลไปคลิปบอร์ด
- Ctrl+A  เลือกภาษาต้นฉบับ (Default: Auto)
- Ctrl+B  เลือกภาษาคำแปล (Default: Thai)
- Ctrl+S  สลับข้อความ/ภาษาต้นฉบับ-คำแปล
- Ctrl+I / Ctrl+O หรือ ลูกศร ขึ้น/ลง -> เลื่อนเลือกในรายการ

ระบบ History (ประวัติ)
-----------------------
- ทุกคำแปลจะถูกบันทึกลงประวัติอัตโนมัติ (บันทึกลงดิสก์ทันที ไม่ต้องกด save)
- Ctrl+H  เปิดดูประวัติ
  - ↑/↓ หรือ Ctrl+I/O  เลื่อนเลือกรายการ
  - Enter              โหลดรายการนั้นกลับมาที่หน้าจอหลัก
  - c                  คัดลอกคำแปลของรายการที่เลือก
  - d                  ลบรายการที่เลือกออกจากประวัติ
  - Ctrl+X (กด 2 ครั้ง) ล้างประวัติทั้งหมด
  - Esc                ปิดหน้าประวัติ

ระบบ Saved (บันทึกไว้)
------------------------
- Ctrl+K  บันทึก/ยกเลิกบันทึก คำแปลปัจจุบัน (⭐)
- Ctrl+P  เปิดดูรายการที่บันทึกไว้ — ใช้ปุ่มเดียวกับหน้าประวัติ
  (↑/↓ เลื่อน, Enter โหลด, c คัดลอก, d ยกเลิกบันทึกรายการนี้,
   Ctrl+X กด 2 ครั้ง ยกเลิกบันทึกทั้งหมด, Esc ปิด)

- Ctrl+C  ออกจากโปรแกรม (ประวัติ/รายการบันทึกจะยังอยู่ครบเมื่อเปิดใหม่)

ข้อมูลจะถูกเก็บไว้ที่ ~/.thai_translator/history.json และ saved.json
"""

import argparse
import asyncio
import atexit
import json
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path

try:
    from prompt_toolkit import Application
    from prompt_toolkit.buffer import Buffer
    from prompt_toolkit.filters import Condition
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.keys import Keys
    from prompt_toolkit.layout import DynamicContainer, HSplit, Layout, VSplit, Window
    from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
    from prompt_toolkit.layout.dimension import D
    from prompt_toolkit.widgets import Frame
    from prompt_toolkit.styles import Style
except ImportError:
    print("ต้องติดตั้งไลบรารีก่อนใช้งาน:")
    print("  pip3 install prompt_toolkit deep-translator")
    sys.exit(1)

try:
    from deep_translator import GoogleTranslator
except ImportError:
    print("ต้องติดตั้งไลบรารีก่อนใช้งาน:")
    print("  pip3 install prompt_toolkit deep-translator")
    sys.exit(1)


# ---------------------------------------------------------------------------
# ตรวจสอบว่ารันบน macOS (สคริปต์นี้เน้นใช้งานบน Mac Terminal เป็นหลัก)
# ---------------------------------------------------------------------------

def warn_if_not_macos():
    if sys.platform != "darwin":
        print("⚠️  สคริปต์นี้ออกแบบมาสำหรับ macOS Terminal โดยเฉพาะ (ใช้ pbcopy/pbpaste)")
        print("   บนระบบปฏิบัติการอื่น การคัดลอก/วางอาจทำงานไม่ถูกต้อง\n")


def set_mac_terminal_title(title: str):
    """ตั้งชื่อแท็บ/หน้าต่างใน Terminal.app หรือ iTerm2"""
    try:
        sys.stdout.write(f"\x1b]0;{title}\x07")
        sys.stdout.flush()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# ที่เก็บข้อมูล History / Saved — ~/.thai_translator/*.json
# ---------------------------------------------------------------------------

DATA_DIR = Path.home() / ".thai_translator"
HISTORY_FILE = DATA_DIR / "history.json"
SAVED_FILE = DATA_DIR / "saved.json"
MAX_HISTORY = 300


def _load_json_list(path: Path):
    try:
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception:
        pass
    return []


def _save_json_list(path: Path, data):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


history_list = _load_json_list(HISTORY_FILE)
saved_list = _load_json_list(SAVED_FILE)


def make_entry(src_lang, tgt_lang, src_text, tgt_text):
    return {
        "id": uuid.uuid4().hex[:12],
        "src_lang": src_lang,
        "tgt_lang": tgt_lang,
        "src_text": src_text,
        "tgt_text": tgt_text,
        "time": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }


def add_history(entry):
    history_list.insert(0, entry)
    del history_list[MAX_HISTORY:]
    _save_json_list(HISTORY_FILE, history_list)


def delete_history_entry(entry_id):
    global history_list
    history_list = [e for e in history_list if e["id"] != entry_id]
    _save_json_list(HISTORY_FILE, history_list)


def clear_history():
    global history_list
    history_list = []
    _save_json_list(HISTORY_FILE, history_list)


def _same_translation(a, b):
    return (
        a["src_text"] == b["src_text"]
        and a["tgt_text"] == b["tgt_text"]
        and a["src_lang"] == b["src_lang"]
        and a["tgt_lang"] == b["tgt_lang"]
    )


def is_entry_saved(entry):
    return any(_same_translation(s, entry) for s in saved_list)


def toggle_saved(entry):
    """เพิ่มลง Saved ถ้ายังไม่มี หรือเอาออกถ้ามีอยู่แล้ว คืนค่า True ถ้าเพิ่งบันทึกเพิ่ม"""
    for s in saved_list:
        if _same_translation(s, entry):
            saved_list.remove(s)
            _save_json_list(SAVED_FILE, saved_list)
            return False
    new_entry = dict(entry)
    new_entry["id"] = uuid.uuid4().hex[:12]
    saved_list.insert(0, new_entry)
    _save_json_list(SAVED_FILE, saved_list)
    return True


def delete_saved_entry(entry_id):
    global saved_list
    saved_list = [e for e in saved_list if e["id"] != entry_id]
    _save_json_list(SAVED_FILE, saved_list)


def clear_saved():
    global saved_list
    saved_list = []
    _save_json_list(SAVED_FILE, saved_list)


def save_all_on_exit():
    _save_json_list(HISTORY_FILE, history_list)
    _save_json_list(SAVED_FILE, saved_list)


atexit.register(save_all_on_exit)


# ---------------------------------------------------------------------------
# โหลดภาษาทั้งหมดจาก deep-translator
# ---------------------------------------------------------------------------

try:
    raw_langs = GoogleTranslator().get_supported_languages(as_dict=True)
    ALL_LANGUAGES = [("auto", "Auto Detect (ตรวจจับอัตโนมัติ)")] + [
        (code, f"{name.title()} ({code})") for name, code in raw_langs.items()
    ]
except Exception:
    ALL_LANGUAGES = [
        ("auto", "Auto Detect (ตรวจจับอัตโนมัติ)"),
        ("th", "Thai (th)"),
        ("en", "English (en)"),
        ("zh-CN", "Chinese (zh-CN)"),
        ("ja", "Japanese (ja)"),
        ("ko", "Korean (ko)"),
    ]

LANG_MAP = dict(ALL_LANGUAGES)

# ---------------------------------------------------------------------------
# สถานะโปรแกรม
# ---------------------------------------------------------------------------

last_translation = ""
last_entry = None  # entry ของคำแปลที่แสดงอยู่บนจอตอนนี้ (ใช้กับ Ctrl+K)
status_text = "วางข้อความด้วย Cmd+V เพื่อแปลทันที หรือกด Ctrl+E เพื่อพิมพ์เอง"
status_kind = "info"  # info | editing | success | copied | error | empty | loading | saved

STATUS_ICON = {
    "info": "💡",
    "editing": "⌨️ ",
    "success": "✅",
    "copied": "📋",
    "error": "⚠️ ",
    "empty": "🔎",
    "loading": "⏳",
    "saved": "⭐",
}

# ตัวเลือกภาษา
src_lang = "auto"
tgt_lang = "th"

# ควบคุมการทำงานของ Spinner Animation
is_loading = False
spinner_frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
spinner_idx = 0

# view_mode: "normal" | "lang_src" | "lang_tgt" | "history" | "saved"
view_mode = "normal"

# สำหรับ Modal เลือกภาษา
search_buffer = Buffer(multiline=False)
filtered_langs = list(ALL_LANGUAGES)
selected_index = 0

# สำหรับหน้า History / Saved
list_selected_index = 0
pending_clear_confirm = False

input_buffer = Buffer(multiline=True)
output_buffer = Buffer()

kb = KeyBindings()


# ---------------------------------------------------------------------------
# ตรรกะการแปล
# ---------------------------------------------------------------------------

def translate_text(text: str, src: str, tgt: str) -> str:
    text = text.strip()
    if not text:
        return ""
    try:
        return GoogleTranslator(source=src, target=tgt).translate(text)
    except Exception as e:
        return f"[แปลไม่สำเร็จ: {e}]"


def set_status(text, kind="info"):
    global status_text, status_kind
    status_text = text
    status_kind = kind


async def animate_spinner(app):
    global spinner_idx, is_loading
    while is_loading:
        spinner_idx = (spinner_idx + 1) % len(spinner_frames)
        app.invalidate()
        await asyncio.sleep(0.08)


def do_translate(text, app):
    global last_translation, is_loading
    if not text.strip():
        return

    actual_src = src_lang
    actual_tgt = tgt_lang
    if actual_src == actual_tgt and actual_src != "auto":
        actual_tgt = "en" if actual_src == "th" else "th"

    is_loading = True
    set_status("กำลังแปล...", "loading")
    app.invalidate()

    asyncio.create_task(animate_spinner(app))

    async def _async_translate():
        global last_translation, is_loading, last_entry
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, translate_text, text, actual_src, actual_tgt
        )
        is_loading = False
        last_translation = result
        output_buffer.text = result

        if result.startswith("[แปลไม่สำเร็จ"):
            set_status(result, "error")
            last_entry = None
        else:
            entry = make_entry(actual_src, actual_tgt, text, result)
            add_history(entry)
            last_entry = entry
            star_hint = "บันทึกแล้ว ⭐" if is_entry_saved(entry) else "Ctrl+K บันทึก"
            set_status(
                f"แปลเรียบร้อย ({actual_src} ➔ {actual_tgt}) ✓  Ctrl+D คัดลอก | {star_hint}",
                "success",
            )
        app.invalidate()

    asyncio.create_task(_async_translate())


def update_filtered_langs():
    global filtered_langs, selected_index
    query = search_buffer.text.lower().strip()
    if query:
        filtered_langs = [
            (code, name) for code, name in ALL_LANGUAGES
            if query in code.lower() or query in name.lower()
        ]
    else:
        filtered_langs = list(ALL_LANGUAGES)

    if view_mode == "lang_tgt":
        filtered_langs = [(c, n) for c, n in filtered_langs if c != "auto"]

    if selected_index >= len(filtered_langs):
        selected_index = max(0, len(filtered_langs) - 1)


def get_current_list():
    return history_list if view_mode == "history" else saved_list


def truncate(text, n=30):
    text = text.replace("\n", " ").strip()
    return text if len(text) <= n else text[: n - 1] + "…"


# ---------------------------------------------------------------------------
# คีย์ลัด
# ---------------------------------------------------------------------------

@Condition
def is_normal_mode():
    return view_mode == "normal"


@Condition
def is_lang_select():
    return view_mode in ("lang_src", "lang_tgt")


@Condition
def is_list_view():
    return view_mode in ("history", "saved")


is_navigable = is_lang_select | is_list_view
closes_with_escape = is_lang_select | is_list_view


# ---- Normal Mode Keys ----

@kb.add(Keys.BracketedPaste, filter=is_normal_mode)
def _(event):
    pasted = event.data
    input_buffer.text = pasted
    input_buffer.cursor_position = len(pasted)
    do_translate(pasted, event.app)


@kb.add("c-e", filter=is_normal_mode)
def _(event):
    input_buffer.text = ""
    set_status("โหมดพิมพ์เอง — พิมพ์ข้อความแล้วกด Enter เพื่อแปล", "editing")
    event.app.layout.focus(input_buffer)
    event.app.invalidate()


@kb.add("enter", filter=is_normal_mode)
def _(event):
    text = input_buffer.text
    if text.strip():
        do_translate(text, event.app)


@kb.add("c-d", filter=is_normal_mode)
def _(event):
    if last_translation:
        subprocess.run("pbcopy", input=last_translation.encode("utf-8"))
        set_status("คัดลอกคำแปลไปยังคลิปบอร์ดแล้ว!", "copied")
    else:
        set_status("ยังไม่มีคำแปลให้คัดลอก", "empty")
    event.app.invalidate()


# Ctrl+A -> เลือกภาษาต้นฉบับ
@kb.add("c-a", filter=is_normal_mode)
def _(event):
    global view_mode, selected_index
    view_mode = "lang_src"
    search_buffer.text = ""
    selected_index = 0
    update_filtered_langs()
    event.app.layout.focus(search_buffer)
    event.app.invalidate()


# Ctrl+B -> เลือกภาษาคำแปล
@kb.add("c-b", filter=is_normal_mode)
def _(event):
    global view_mode, selected_index
    view_mode = "lang_tgt"
    search_buffer.text = ""
    selected_index = 0
    update_filtered_langs()
    event.app.layout.focus(search_buffer)
    event.app.invalidate()


# Ctrl+S -> สลับข้อความและภาษา
@kb.add("c-s", filter=is_normal_mode)
def _(event):
    global src_lang, tgt_lang
    new_src = tgt_lang
    new_tgt = src_lang if src_lang != "auto" else "th"
    src_lang, tgt_lang = new_src, new_tgt

    in_text = input_buffer.text
    out_text = output_buffer.text
    input_buffer.text = out_text
    output_buffer.text = in_text

    set_status(f"สลับข้อความและภาษาแล้ว ({src_lang} ⇆ {tgt_lang})", "info")
    if input_buffer.text.strip():
        do_translate(input_buffer.text, event.app)
    else:
        event.app.invalidate()


# Ctrl+H -> เปิดดูประวัติ
@kb.add("c-h", filter=is_normal_mode)
def _(event):
    global view_mode, list_selected_index, pending_clear_confirm
    view_mode = "history"
    list_selected_index = 0
    pending_clear_confirm = False
    event.app.invalidate()


# Ctrl+P -> เปิดดูรายการที่บันทึกไว้
@kb.add("c-p", filter=is_normal_mode)
def _(event):
    global view_mode, list_selected_index, pending_clear_confirm
    view_mode = "saved"
    list_selected_index = 0
    pending_clear_confirm = False
    event.app.invalidate()


# Ctrl+K -> บันทึก/ยกเลิกบันทึก คำแปลปัจจุบัน
@kb.add("c-k", filter=is_normal_mode)
def _(event):
    if not last_entry:
        set_status("ยังไม่มีคำแปลให้บันทึก — แปลข้อความก่อนแล้วค่อยกด Ctrl+K", "empty")
    else:
        added = toggle_saved(last_entry)
        if added:
            set_status("บันทึกคำแปลนี้ไว้แล้ว ⭐  (ดูทั้งหมดที่ Ctrl+P)", "saved")
        else:
            set_status("ยกเลิกบันทึกคำแปลนี้แล้ว", "info")
    event.app.invalidate()


@kb.add("c-c")
def _(event):
    event.app.exit()


# ---- Navigation ที่ใช้ร่วมกัน (เลือกภาษา / ประวัติ / บันทึก) ----

@kb.add("c-i", filter=is_navigable)
@kb.add("up", filter=is_navigable)
def _(event):
    global selected_index, list_selected_index, pending_clear_confirm
    pending_clear_confirm = False
    if view_mode in ("lang_src", "lang_tgt"):
        if filtered_langs:
            selected_index = (selected_index - 1) % len(filtered_langs)
    else:
        data = get_current_list()
        if data:
            list_selected_index = (list_selected_index - 1) % len(data)
    event.app.invalidate()


@kb.add("c-o", filter=is_navigable)
@kb.add("down", filter=is_navigable)
def _(event):
    global selected_index, list_selected_index, pending_clear_confirm
    pending_clear_confirm = False
    if view_mode in ("lang_src", "lang_tgt"):
        if filtered_langs:
            selected_index = (selected_index + 1) % len(filtered_langs)
    else:
        data = get_current_list()
        if data:
            list_selected_index = (list_selected_index + 1) % len(data)
    event.app.invalidate()


@kb.add("escape", filter=closes_with_escape)
def _(event):
    global view_mode, pending_clear_confirm
    view_mode = "normal"
    pending_clear_confirm = False
    event.app.layout.focus(input_window)
    event.app.invalidate()


# ---- Modal เลือกภาษา ----

@kb.add("enter", filter=is_lang_select)
def _(event):
    global src_lang, tgt_lang, view_mode
    if filtered_langs and 0 <= selected_index < len(filtered_langs):
        chosen_code, chosen_name = filtered_langs[selected_index]
        if view_mode == "lang_src":
            src_lang = chosen_code
            set_status(f"เปลี่ยนภาษาต้นฉบับเป็น: {chosen_name}", "info")
        elif view_mode == "lang_tgt":
            tgt_lang = chosen_code
            set_status(f"เปลี่ยนภาษาคำแปลเป็น: {chosen_name}", "info")
    view_mode = "normal"
    event.app.layout.focus(input_window)
    if input_buffer.text.strip():
        do_translate(input_buffer.text, event.app)
    else:
        event.app.invalidate()


# ---- หน้า History / Saved ----

@kb.add("enter", filter=is_list_view)
def _(event):
    global view_mode, last_translation, last_entry, src_lang, tgt_lang
    data = get_current_list()
    if data and 0 <= list_selected_index < len(data):
        e = data[list_selected_index]
        input_buffer.text = e["src_text"]
        output_buffer.text = e["tgt_text"]
        last_translation = e["tgt_text"]
        last_entry = e
        src_lang = e["src_lang"]
        tgt_lang = e["tgt_lang"]
        set_status("โหลดคำแปลนี้กลับมาแล้ว — Ctrl+D คัดลอก | Ctrl+K บันทึก", "success")
    view_mode = "normal"
    event.app.layout.focus(input_window)
    event.app.invalidate()


@kb.add("c", filter=is_list_view)
def _(event):
    global pending_clear_confirm
    pending_clear_confirm = False
    data = get_current_list()
    if data and 0 <= list_selected_index < len(data):
        e = data[list_selected_index]
        subprocess.run("pbcopy", input=e["tgt_text"].encode("utf-8"))
        set_status("คัดลอกคำแปลจากรายการนี้ไปคลิปบอร์ดแล้ว", "copied")
    else:
        set_status("ไม่มีรายการให้คัดลอก", "empty")
    event.app.invalidate()


@kb.add("d", filter=is_list_view)
def _(event):
    global list_selected_index, pending_clear_confirm
    pending_clear_confirm = False
    data = get_current_list()
    if data and 0 <= list_selected_index < len(data):
        e = data[list_selected_index]
        if view_mode == "history":
            delete_history_entry(e["id"])
            set_status("ลบรายการนี้ออกจากประวัติแล้ว", "info")
        else:
            delete_saved_entry(e["id"])
            set_status("ยกเลิกบันทึกรายการนี้แล้ว", "info")
        new_data = get_current_list()
        if list_selected_index >= len(new_data):
            list_selected_index = max(0, len(new_data) - 1)
    else:
        set_status("ไม่มีรายการให้ลบ", "empty")
    event.app.invalidate()


@kb.add("c-x", filter=is_list_view)
def _(event):
    global pending_clear_confirm, list_selected_index
    data = get_current_list()
    if not data:
        set_status("ไม่มีรายการให้ล้าง", "empty")
        event.app.invalidate()
        return

    if pending_clear_confirm:
        if view_mode == "history":
            clear_history()
            set_status("ล้างประวัติทั้งหมดแล้ว 🗑", "info")
        else:
            clear_saved()
            set_status("ยกเลิกบันทึกทั้งหมดแล้ว 🗑", "info")
        list_selected_index = 0
        pending_clear_confirm = False
    else:
        pending_clear_confirm = True
        label = "ประวัติ" if view_mode == "history" else "รายการที่บันทึกไว้"
        set_status(f"กด Ctrl+X อีกครั้งเพื่อยืนยันการล้าง{label}ทั้งหมด", "error")
    event.app.invalidate()


# ---------------------------------------------------------------------------
# หน้าจอ (UI) — จัดวางสไตล์ Google Translate: บาร์เลือกภาษา + สองแผงคู่กัน
# ---------------------------------------------------------------------------

def get_header_fragments():
    return [
        ("class:header", "  🌐  "),
        ("class:header-title", "THAI TRANSLATOR"),
        ("class:header", "  ·  Google-style  ·  macOS Terminal   "),
        ("class:header-count", f"🕒 ประวัติ {len(history_list)}   ⭐ บันทึกไว้ {len(saved_list)}  "),
    ]


def get_langbar_fragments():
    src_name = LANG_MAP.get(src_lang, src_lang)
    tgt_name = LANG_MAP.get(tgt_lang, tgt_lang)
    return [
        ("class:langbar", "   "),
        ("class:langbar-chip", f" {src_name} "),
        ("class:langbar", "   ⇄ (⌃S)   "),
        ("class:langbar-chip-tgt", f" {tgt_name} "),
        ("class:langbar", "    (⌃A ต้นฉบับ / ⌃B คำแปล)"),
    ]


def get_hint_fragments():
    return [
        ("class:hint-label", " ⌘V "), ("class:hint-key", "แปล"),
        ("class:hint-label", " ⌃E "), ("class:hint-key", "พิมพ์"),
        ("class:hint-label", " ⌃S "), ("class:hint-key", "สลับ"),
        ("class:hint-label", " ⌃D "), ("class:hint-key", "ก๊อป"),
        ("class:hint-label", " ⌃K "), ("class:hint-key", "บันทึก⭐"),
        ("class:hint-label", " ⌃H "), ("class:hint-key", "ประวัติ"),
        ("class:hint-label", " ⌃P "), ("class:hint-key", "ที่บันทึก"),
        ("class:hint-label", " ⌃C "), ("class:hint-key", "ออก "),
    ]


def get_status_fragments():
    if is_loading:
        icon = spinner_frames[spinner_idx]
        style = "class:status-loading"
    else:
        icon = STATUS_ICON.get(status_kind, "💡")
        style = f"class:status-{status_kind}"
    return [(style, f"  {icon}  {status_text}  ")]


def get_lang_list_fragments():
    update_filtered_langs()
    fragments = []
    if not filtered_langs:
        fragments.append(("class:lang-item", "  ไม่พบภาษาที่ค้นหา\n"))
    else:
        max_visible = 8
        start = max(0, selected_index - max_visible // 2)
        end = min(len(filtered_langs), start + max_visible)
        for idx in range(start, end):
            code, name = filtered_langs[idx]
            if idx == selected_index:
                fragments.append(("class:lang-selected", f" ➔  [{code}] {name}\n"))
            else:
                fragments.append(("class:lang-item", f"    [{code}] {name}\n"))
    return fragments


def get_list_fragments():
    data = get_current_list()
    fragments = []
    if not data:
        msg = "ยังไม่มีประวัติการแปล — เริ่มแปลข้อความเพื่อให้ระบบบันทึกอัตโนมัติ" \
            if view_mode == "history" else \
            "ยังไม่มีรายการที่บันทึกไว้ — กด Ctrl+K ตอนแปลเสร็จเพื่อบันทึก ⭐"
        fragments.append(("class:lang-item", f"  {msg}\n"))
        return fragments

    max_visible = 10
    start = max(0, list_selected_index - max_visible // 2)
    end = min(len(data), start + max_visible)
    for idx in range(start, end):
        e = data[idx]
        star = "⭐ " if view_mode == "history" and is_entry_saved(e) else "   "
        line = (
            f"{star}[{e['src_lang']}➔{e['tgt_lang']}] "
            f"{truncate(e['src_text'], 26)}  ➜  {truncate(e['tgt_text'], 26)}   ({e['time']})\n"
        )
        if idx == list_selected_index:
            fragments.append(("class:lang-selected", " ➔ " + line))
        else:
            fragments.append(("class:lang-item", "   " + line))
    return fragments


header_window = Window(
    FormattedTextControl(get_header_fragments), height=1, style="class:header-bar"
)
langbar_window = Window(
    FormattedTextControl(get_langbar_fragments), height=1, style="class:langbar-bar"
)
hint_window = Window(
    FormattedTextControl(get_hint_fragments), height=1, style="class:hint-bar"
)
status_window = Window(FormattedTextControl(get_status_fragments), height=1)

input_window = Window(BufferControl(buffer=input_buffer), height=D(min=6), wrap_lines=True)
output_window = Window(BufferControl(buffer=output_buffer), height=D(min=6), wrap_lines=True)

input_frame = Frame(
    input_window,
    title="📥  ข้อความต้นฉบับ",
    style="class:input-frame",
)
output_frame = Frame(
    output_window,
    title="🌐  คำแปลภาษา",
    style="class:output-frame",
)

# แผงคู่แบบ Google Translate — ข้อความต้นฉบับ | คำแปล วางเคียงข้างกัน
dual_pane = VSplit(
    [
        input_frame,
        Window(width=1, char="│", style="class:pane-divider"),
        output_frame,
    ]
)

# Modal สำหรับเลือกภาษา
search_window = Window(BufferControl(buffer=search_buffer), height=1)
lang_list_window = Window(FormattedTextControl(get_lang_list_fragments), height=8)

search_frame = Frame(
    HSplit([
        Window(FormattedTextControl([("class:hint-key", " 🔍 พิมพ์ชื่อ/รหัสภาษา (⌃I ขึ้น, ⌃O ลง, Enter ตกลง, Esc ยกเลิก):")]), height=1),
        search_window,
        Window(height=1, char="─"),
        lang_list_window,
    ]),
    title="🌐  เลือกภาษา",
    style="class:modal-frame",
)

# หน้า History / Saved
list_window = Window(FormattedTextControl(get_list_fragments), height=D(min=10))


def get_list_frame_title():
    if view_mode == "history":
        return f"🕒  ประวัติการแปล  ({len(history_list)} รายการ)"
    return f"⭐  รายการที่บันทึกไว้  ({len(saved_list)} รายการ)"


list_frame = Frame(
    HSplit([
        Window(
            FormattedTextControl(
                [("class:hint-key", " ↑↓/⌃I⌃O เลื่อน  ·  Enter โหลด  ·  c คัดลอก  ·  d ลบ  ·  ⌃X (x2) ล้างทั้งหมด  ·  Esc ปิด")]
            ),
            height=1,
        ),
        Window(height=1, char="─"),
        list_window,
    ]),
    title="",
    style="class:modal-frame",
)


def get_main_container():
    if view_mode in ("lang_src", "lang_tgt"):
        title = "🌐 เลือกภาษาต้นฉบับ (Source)" if view_mode == "lang_src" else "🌐 เลือกภาษาคำแปล (Target)"
        search_frame.title = title
        return HSplit([
            header_window,
            langbar_window,
            hint_window,
            Window(height=1, char=" "),
            search_frame,
            Window(height=1, char=" "),
            status_window,
        ], padding_char=" ")
    elif view_mode in ("history", "saved"):
        list_frame.title = get_list_frame_title()
        return HSplit([
            header_window,
            langbar_window,
            hint_window,
            Window(height=1, char=" "),
            list_frame,
            Window(height=1, char=" "),
            status_window,
        ], padding_char=" ")
    else:
        return HSplit([
            header_window,
            langbar_window,
            hint_window,
            Window(height=1, char=" "),
            dual_pane,
            Window(height=1, char=" "),
            status_window,
        ], padding_char=" ")


root_container = DynamicContainer(get_main_container)

style = Style.from_dict(
    {
        # แถบหัวเรื่อง
        "header-bar": "bg:#0f1220",
        "header": "bg:#0f1220 fg:#a5b4fc",
        "header-title": "bg:#0f1220 fg:#f5f3ff bold",
        "header-count": "bg:#0f1220 fg:#facc15",
        # แถบเลือกภาษาสไตล์ Google Translate (chip ซ้าย-ขวา)
        "langbar-bar": "bg:#12162a",
        "langbar": "bg:#12162a fg:#8891b3",
        "langbar-chip": "bg:#1d2444 fg:#7dd3fc bold",
        "langbar-chip-tgt": "bg:#1d2444 fg:#facc15 bold",
        # แถบคำแนะนำคีย์ลัด
        "hint-bar": "bg:#161a2c",
        "hint-label": "bg:#161a2c fg:#8891b3",
        "hint-key": "bg:#161a2c fg:#facc15 bold",
        # กรอบข้อความ (สองแผงคู่กันแบบ Google Translate)
        "input-frame frame.border": "fg:#38bdf8",
        "input-frame frame.label": "fg:#38bdf8 bold",
        "output-frame frame.border": "fg:#facc15",
        "output-frame frame.label": "fg:#facc15 bold",
        "pane-divider": "fg:#2b3154",
        # Modal เลือกภาษา / History / Saved
        "modal-frame frame.border": "fg:#a855f7",
        "modal-frame frame.label": "fg:#a855f7 bold",
        "lang-selected": "bg:#3b0764 fg:#f0abfc bold",
        "lang-item": "fg:#e9d5ff",
        # แถบสถานะ
        "status-info": "bg:#1e2030 fg:#7dd3fc",
        "status-editing": "bg:#1e2030 fg:#facc15 bold",
        "status-success": "bg:#1e2030 fg:#4ade80 bold",
        "status-copied": "bg:#1e2030 fg:#c4b5fd bold",
        "status-error": "bg:#1e2030 fg:#f87171 bold",
        "status-empty": "bg:#1e2030 fg:#94a3b8",
        "status-loading": "bg:#1e2030 fg:#f43f5e bold",
        "status-saved": "bg:#1e2030 fg:#fde047 bold",
    }
)

app = Application(
    layout=Layout(root_container, focused_element=input_window),
    key_bindings=kb,
    full_screen=True,
    style=style,
    mouse_support=True,
    refresh_interval=0.05,
)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--clipboard",
        "-c",
        action="store_true",
        help="แปลข้อความจากคลิปบอร์ดทันทีตอนเปิดโปรแกรม (ใช้กับ Shortcuts บน Mac)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    warn_if_not_macos()
    set_mac_terminal_title("Thai Translator")
    args = parse_args()

    if args.clipboard:
        clip = subprocess.run("pbpaste", capture_output=True, text=True).stdout
        if clip.strip():
            input_buffer.text = clip
            input_buffer.cursor_position = len(clip)
            result = translate_text(clip, src_lang, tgt_lang)
            last_translation = result
            output_buffer.text = result
            if not result.startswith("[แปลไม่สำเร็จ"):
                entry = make_entry(src_lang, tgt_lang, clip, result)
                add_history(entry)
                last_entry = entry
            set_status("แปลจากคลิปบอร์ดอัตโนมัติแล้ว ✓  Ctrl+D คัดลอก | Ctrl+K บันทึก", "success")
        else:
            set_status("คลิปบอร์ดว่างอยู่ — วาง (Cmd+V) หรือกด Ctrl+E เพื่อพิมพ์เอง", "empty")

    app.run()
