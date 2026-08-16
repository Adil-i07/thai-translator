<meta name="google-site-verification" content="4v4lHIqqX5PVCBApjN97Nx2bJQQ1GmC764bjHbtkiNk" />

---

# ⇄ Thai Translator v1.25
> สคริปต์โปรแกรมแปลภาษาความเร็วสูงสำหรับ Terminal บน macOS

---

## 📥 การดาวน์โหลดไฟล์ติดตั้ง

ดาวน์โหลดไฟล์ทั้ง 3 ไฟล์ (`open_translator.sh`, `install.sh`, `thai_translator.py`) แล้วนำไปไว้ในโฟลเดอร์ **`~/Downloads`**:

* **ช่องทางที่ 1 (แนะนำ):** ดาวน์โหลดผ่านเว็บ [thai-t.wasmer.app](https://thai-t.wasmer.app/)
* **ช่องทางที่ 2:** ดาวน์โหลดไฟล์จาก [Releases](https://github.com/Adil-i07/thai-translator/releases/tag/v1.25) หรือหน้า Repository นี้โดยตรงลงโฟลเดอร์ `~/Downloads`

---

## 🚀 1. ขั้นตอนการติดตั้งผ่าน Terminal

1. เปิดแอปพลิเคชัน **Terminal** บน Mac (`⌘` + `Spacebar` แล้วพิมพ์ค้นหา `Terminal`)
2. คัดลอกคำสั่งด้านล่างนี้ไปวางใน Terminal แล้วกด **Enter**:

```bash
cd ~/Downloads
bash install.sh
```

> 💡 **วิธีเริ่มใช้งาน:** เมื่อติดตั้งเสร็จแล้ว พิมพ์คำสั่ง ```th``` ใน Terminal แล้วกด Enter ได้ทันที

---

## ⚡ 2. ตั้งค่าคีย์ลัดแปลด่วน (macOS Shortcuts)

ตั้งค่าคีย์ลัดระบบเพื่อให้กดแปลข้อความที่คัดลอกได้ทันทีจากทุกหน้าจอ:

* 📲 **ติดตั้งแบบอัตโนมัติ:** เปิดลิงก์นี้บน Safari บน Mac 👉 [เปิด Shortcut บน Mac](https://www.icloud.com/shortcuts/dafba31c00d844cbbdca1c51ff99696b)

<details>
<summary>🛠️ ตั้งค่าด้วยตนเอง (สำหรับผู้ใช้ขั้นสูง)</summary>

1. เปิดแอป **Shortcuts** (คำสั่งลัด) บน Mac แล้วสร้าง Shortcut ใหม่
2. เพิ่มแอ็กชัน **Run Shell Script** แล้วตั้งค่าดังนี้:
   * **Shell:** `/bin/bash`
   * **Pass Input:** `as arguments`
   * **Script Input Box:**
     ```bash
     bash "$HOME/.thai-translator/open_translator.sh"
     ```
3. กดไอคอน **ℹ️ (Info)** → ติ๊กถูก **"Use as Quick Action"** แล้วกำหนดคีย์ลัดตามต้องการ (เช่น `⌘` + `⇧` + `T`)

</details>
