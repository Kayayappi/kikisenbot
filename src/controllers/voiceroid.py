import time
import pyperclip
from pywinauto import Application
from pywinauto.keyboard import send_keys
 
class VoiceroidController:
    def __init__(self):
        self.exe_name = "voicepeak.exe"
 
    def speak(self, text):
        """
        VOICEPEAK重音テトにテキストを入力し、再生する
        """
        print(f"--- 読み上げ実行: {text[:10]}... ---")
        try:
            # 1. VOICEPEAKに接続
            app = Application(backend="uia").connect(path=self.exe_name)
            dlg = app.window(title_re=".*Voicepeak.*")
            dlg.set_focus()
            time.sleep(0.3)
 
            # 2. テキストエリアをクリックしてフォーカス
            input_area = dlg.child_window(control_type="Edit", found_index=0)
            input_area.click_input()
            time.sleep(0.2)
 
            # 3. 全選択 → クリップボード経由で貼り付け
            send_keys('^a')
            time.sleep(0.1)
            pyperclip.copy(text)
            send_keys('^v')
            time.sleep(0.3)
 
            # 4. 再生ショートカット(F5)を送信
            send_keys('{F5}')
 
            return True
        except Exception as e:
            print(f"VOICEPEAK再生エラー: {e}")
            return False
 
    def stop(self):
        """再生停止"""
        try:
            app = Application(backend="uia").connect(path=self.exe_name)
            dlg = app.window(title_re=".*Voicepeak.*")
            dlg.set_focus()
            send_keys('{F6}')
        except:
            pass