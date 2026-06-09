import time
import pyperclip
from pywinauto import Application
from pywinauto.keyboard import send_keys


# 感情プリセットごとのバー値定義 (0-100)
# 順序: [High, Low, Whisper, Power, Sweet]
EMOTION_BAR_VALUES = {
    "teto-overactive": [100, 0, 0, 0, 0],
    "teto-low-key":    [0, 100, 0, 0, 0],
    "teto-whisper":    [0, 0, 100, 0, 0],
    "teto-powerful":   [0, 0, 0, 100, 0],
    "teto-sweet":      [0, 0, 0, 0, 100],
}

# 感情バーの数値入力フィールド (High, Low, Whisper, Power, Sweet の順)
# ※ VOICEPEAKのUIツリーで「感情」セクション内、各バー左の数値入力コントロール
EMOTION_EDIT_IDS = [
    '感情Custom2',   # High
    '感情Custom5',   # Low
    '感情Custom8',   # Whisper
    '感情Custom11',  # Power
    '感情Custom14',  # Sweet
]


class VoiceroidController:
    def __init__(self):
        self.exe_name = "voicepeak.exe"
        self.current_emotion = None

    def _get_main_dialog(self):
        """VOICEPEAKのメインウィンドウを取得する"""
        app = Application(backend="uia").connect(path=self.exe_name)
        dlg = app.window(title_re=".*Voicepeak.*", found_index=0)
        dlg.set_focus()
        return dlg

    def set_emotion(self, dlg, emotion: str):
        """
        VOICEPEAKの感情を数値入力フィールドに直接値を入力して設定する

        Args:
            dlg: VOICEPEAKのダイアログ
            emotion: "teto-overactive" | "teto-low-key" | "teto-whisper" |
                     "teto-powerful" | "teto-sweet"
        """
        if self.current_emotion == emotion:
            return

        values = EMOTION_BAR_VALUES.get(emotion, [0, 100, 0, 0, 0])

        try:
            for edit_id, value in zip(EMOTION_EDIT_IDS, values):
                edit = dlg[edit_id]
                edit.click_input()
                time.sleep(0.05)
                send_keys('^a')
                time.sleep(0.05)
                send_keys(str(value), pause=0.02)
                time.sleep(0.05)
                send_keys('{TAB}')
                time.sleep(0.1)

            self.current_emotion = emotion
            print(f"  感情数値設定完了: {emotion} -> {values}")

        except Exception as e:
            print(f"  感情数値設定失敗（{emotion}）: {e}")

    def speak(self, text, emotion: str = "teto-low-key"):
        """
        VOICEPEAK重音テトにテキストを入力し、感情を設定して再生する

        Args:
            text: 読み上げるテキスト
            emotion: 感情プリセット名
        """
        print(f"--- 読み上げ実行: {text[:10]}... (感情: {emotion}) ---")
        try:
            # 1. VOICEPEAKに接続
            dlg = self._get_main_dialog()
            time.sleep(0.3)

            # 2. 感情バーを設定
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
            dlg = self._get_main_dialog()
            send_keys('{F6}')
        except:
            pass
