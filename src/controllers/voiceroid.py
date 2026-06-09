import time
import pyperclip
from pywinauto import Application
from pywinauto.keyboard import send_keys
 
 
# VOICEPEAKプリセット名のマッピング
# ComboBox内の表示名 → 内部名
# ※ VOICEPEAKのドロップダウンに表示される実際の名前に合わせてください
EMOTION_PRESET_MAP = {
    "teto-overactive": "Overactive",
    "teto-low-key": "Low",
    "teto-whisper": "Whisper",
    "teto-powerful": "Powerful",
    "teto-sweet": "Sweet",
}
 
 
class VoiceroidController:
    def __init__(self):
        self.exe_name = "voicepeak.exe"
        self.current_emotion = None
 
    def set_emotion(self, dlg, emotion: str):
        """
        VOICEPEAKの感情プリセットComboBoxを操作して切り替える
 
        Args:
            dlg: VOICEPEAKのダイアログ
            emotion: "teto-overactive" | "teto-low-key" | "teto-whisper" |
                     "teto-powerful" | "teto-sweet"
        """
        if self.current_emotion == emotion:
            return  # 同じプリセットなら切り替え不要
 
        # VOICEPEAK上の表示名を取得
        preset_name = EMOTION_PRESET_MAP.get(emotion, "Low")
 
        try:
            # 感情プリセットのComboBoxを取得
            # control_type="ComboBox" の2番目（found_index=1）が感情用
            # ※ 1番目(found_index=0)は「バージョン」の「最新」ComboBox
            emotion_combo = dlg.child_window(control_type="ComboBox", found_index=1)
            emotion_combo.click_input()
            time.sleep(0.3)
 
            # ドロップダウンからプリセット名を選択
            # ComboBoxを展開した後、リストアイテムをクリック
            try:
                preset_item = dlg.child_window(title=preset_name, control_type="ListItem")
                preset_item.click_input()
            except Exception:
                # ListItemが見つからない場合、テキスト入力で選択を試みる
                emotion_combo.type_keys(preset_name, with_spaces=True)
                send_keys('{ENTER}')
 
            time.sleep(0.3)
            self.current_emotion = emotion
            print(f"  感情プリセット変更: {emotion} → {preset_name}")
            send_keys('{ENTER}')
 
        except Exception as e:
            print(f"  感情プリセット変更失敗（{emotion}）: {e}")
 
    def speak(self, text, emotion: str = "teto-low-key"):
        """
        VOICEPEAK重音テトにテキストを入力し、感情プリセットを設定して再生する
 
        Args:
            text: 読み上げるテキスト
            emotion: 感情プリセット名
        """
        print(f"--- 読み上げ実行: {text[:10]}... (感情: {emotion}) ---")
        try:
            # 1. VOICEPEAKに接続
            app = Application(backend="uia").connect(path=self.exe_name)
            dlg = app.window(title_re=".*Voicepeak.*")
            dlg.set_focus()
            time.sleep(0.3)
 
            # 2. ★ 感情プリセットを設定
            self.set_emotion(dlg, emotion)
 
            # 3. テキストエリアをクリックしてフォーカス
            input_area = dlg.child_window(control_type="Edit", found_index=0)
            input_area.click_input()
            time.sleep(0.2)
 
            # 4. 全選択 → クリップボード経由で貼り付け
            send_keys('^a')
            time.sleep(0.1)
            pyperclip.copy(text)
            send_keys('^v')
            time.sleep(0.3)
 
            # 5. 再生ショートカット(F5)を送信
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