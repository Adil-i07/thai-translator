#!/bin/bash
# open_translator.sh
# สคริปต์นี้เปิด Terminal ใหม่ แล้วรันตัวแปลภาษาไทยพร้อมแปลคลิปบอร์ดอัตโนมัติทันที
# ใช้ร่วมกับ macOS Shortcuts (Action: Run Shell Script)

SCRIPT_PATH="$HOME/.thai-translator/thai_translator.py"

osascript <<EOF
tell application "Terminal"
    activate
    do script "python3 '$SCRIPT_PATH' --clipboard"
end tell
EOF
