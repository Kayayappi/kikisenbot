import subprocess
import tempfile
import os

# 感情プリセット定義
EMOTION_PRESETS = {
    "teto-overactive": "high=100,low=0,whisper=0,powerful=0,sweet=0",
    "teto-low-key":    "high=0,low=100,whisper=0,powerful=0,sweet=0",
    "teto-whisper":    "high=0,low=0,whisper=100,powerful=0,sweet=0",
    "teto-powerful":   "high=0,low=0,whisper=0,powerful=100,sweet=0",
    "teto-sweet":      "high=0,low=0,whisper=0,powerful=0,sweet=100",
}

class VoiceroidController:
    def __init__(self):
        self.voicepeak_path = r"C:\Program Files\VOICEPEAK\voicepeak.exe"
        self.narrator = "Kasane Teto"
        self.speed = 135
        self.pitch = -75

    def create_voice_file(self, text, emotion: str = "teto-low-key") -> str:
        """
        VOICEPEAKで音声を生成し、生成された一時ファイルのパスを返す（再生はしない）
        """
        emotion_str = EMOTION_PRESETS.get(emotion, EMOTION_PRESETS["teto-low-key"])

        # Windowsにロックされない形の一時ファイルを作成
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        wav_path = tmp_file.name
        tmp_file.close()

        cmd = [
            self.voicepeak_path,
            "-s", text,
            "-n", self.narrator,
            "-e", emotion_str,
            "-o", wav_path,  # ファイルへ出力
            "--speed", str(self.speed),
            "--pitch", str(self.pitch)
        ]

        try:
            # バックグラウンドで音声ファイルを生成
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(wav_path):
                return wav_path
        except Exception as e:
            print(f"VOICEPEAKファイル生成エラー: {e}")
            if os.path.exists(wav_path):
                os.remove(wav_path)
        
        return None