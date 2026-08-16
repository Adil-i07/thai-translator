#!/bin/bash
# ติดตั้งตัวแปลภาษาไทยสำหรับ Terminal บน Mac
# วิธีใช้: เปิด Terminal แล้วรัน:  bash install.sh

set -e

INSTALL_DIR="$HOME/.thai-translator"
SCRIPT_NAME="thai_translator.py"
LAUNCHER_NAME="open_translator.sh"

echo "📦 กำลังติดตั้งไลบรารีที่จำเป็น..."
pip3 install --user prompt_toolkit deep-translator --quiet

echo "📁 กำลังคัดลอกสคริปต์ไปที่ $INSTALL_DIR ..."
mkdir -p "$INSTALL_DIR"
cp "$(dirname "$0")/$SCRIPT_NAME" "$INSTALL_DIR/$SCRIPT_NAME"
cp "$(dirname "$0")/$LAUNCHER_NAME" "$INSTALL_DIR/$LAUNCHER_NAME"
chmod +x "$INSTALL_DIR/$SCRIPT_NAME" "$INSTALL_DIR/$LAUNCHER_NAME"

# หาไฟล์ shell config (zsh คือค่าเริ่มต้นของ macOS ปัจจุบัน)
SHELL_RC="$HOME/.zshrc"
[ -n "$BASH_VERSION" ] && [ -f "$HOME/.bash_profile" ] && SHELL_RC="$HOME/.bash_profile"

ALIAS_LINE="alias th='python3 $INSTALL_DIR/$SCRIPT_NAME'"

if ! grep -Fq "$ALIAS_LINE" "$SHELL_RC" 2>/dev/null; then
    echo "" >> "$SHELL_RC"
    echo "# Thai Translator" >> "$SHELL_RC"
    echo "$ALIAS_LINE" >> "$SHELL_RC"
    echo "✅ เพิ่มคำสั่ง 'th' ไว้ใน $SHELL_RC แล้ว"
else
    echo "ℹ️  คำสั่ง 'th' มีอยู่แล้วใน $SHELL_RC"
fi

echo ""
echo "🎉 ติดตั้งเสร็จแล้ว!"
echo "ปิดแล้วเปิด Terminal ใหม่ (หรือรัน: source $SHELL_RC)"
echo "จากนั้นพิมพ์คำสั่ง:  th"
echo ""
echo "🔗 คำสั่งสำหรับใช้ทำ macOS Shortcut (เปิด Terminal + แปลคลิปบอร์ดอัตโนมัติ):"
echo "   bash $INSTALL_DIR/$LAUNCHER_NAME"
