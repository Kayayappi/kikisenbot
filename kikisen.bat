@echo off
setlocal

:: 1. VOICEROIDの起動
:: インストール先のパスはご自身の環境に合わせて書き換えてください
echo VOICEROIDを起動しています...
start "" "C:\Program Files (x86)\AHS\VOICEROID2\VoiceroidEditor.exe""

:: 2. Pythonプログラムの実行
:: パスにスペースが含まれる場合は "" で囲んでください
echo Pythonプログラムを実行しています...
python "C:\workspase\kikisenbot\kikisenbot\main.py"

pause