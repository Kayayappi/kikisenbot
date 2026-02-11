import time
from pywinauto import Application

class VoiceroidController:
    def __init__(self):
        self.exe_name = "VoiceroidEditor.exe"

    def speak(self, text):
        """
        VOICEROID2にテキストを入力し、再生ボタン(F5)を押す
        """
        print(f"--- 読み上げ実行: {text[:10]}... ---")
        try:
            # 1. VOICEROID2に接続
            app = Application(backend="uia").connect(path=self.exe_name)
            dlg = app.window(title_re=".*VOICEROID2.*")
            dlg.set_focus()

            # 2. テキストエリアに入力
            input_area = dlg.child_window(control_type="Edit", found_index=0)
            input_area.set_edit_text(text)
            
            # 3. 再生ショートカット(F5)を送信
            time.sleep(0.1)
            dlg.type_keys("{F5}")
            
            return True
        except Exception as e:
            print(f"VOICEROID再生エラー: {e}")
            return False

    def stop(self):
        """再生停止(F6)"""
        try:
            app = Application(backend="uia").connect(path=self.exe_name)
            dlg = app.window(title_re=".*VOICEROID2.*")
            dlg.type_keys("{F6}")
        except:
            pass