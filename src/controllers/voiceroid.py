import subprocess
import tempfile
import os
import logging

logger = logging.getLogger(__name__)

# 感情プリセット定義（VOICEPEAKの実際の感情名を使用）
EMOTION_PRESETS = {
    "teto-overactive": "teto-overactive=100,teto-low-key=0,teto-whisper=0,teto-powerful=0,teto-sweet=0",
    "teto-low-key":    "teto-overactive=0,teto-low-key=100,teto-whisper=0,teto-powerful=0,teto-sweet=0",
    "teto-whisper":    "teto-overactive=0,teto-low-key=0,teto-whisper=100,teto-powerful=0,teto-sweet=0",
    "teto-powerful":   "teto-overactive=0,teto-low-key=0,teto-whisper=0,teto-powerful=100,teto-sweet=0",
    "teto-sweet":      "teto-overactive=0,teto-low-key=0,teto-whisper=0,teto-powerful=0,teto-sweet=100",
}

class VoiceroidController:
    def __init__(self):
        self.voicepeak_path = os.getenv(
            "VOICEPEAK_PATH", r"C:\Program Files\VOICEPEAK\voicepeak.exe"
        )
        self.narrator = "Kasane Teto"
        self.speed = 120
        self.pitch = 0

    def create_voice_file(self, text, emotion: str = "teto-sweet") -> str:
        """
        VOICEPEAKで音声を生成し、生成された一時ファイルのパスを返す（再生はしない）
        """
        emotion_str = EMOTION_PRESETS.get(emotion, EMOTION_PRESETS["teto-sweet"])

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
            logger.info(f"VOICEPEAK実行: narrator={self.narrator}, emotion={emotion}")
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                logger.error(f"VOICEPEAK異常終了 (code={result.returncode}): {result.stderr}")
            if os.path.exists(wav_path):
                file_size = os.path.getsize(wav_path)
                logger.info(f"WAVファイル生成完了: {wav_path} ({file_size} bytes)")
                if file_size < 100:
                    logger.warning(f"WAVファイルが小さすぎます ({file_size} bytes)。VOICEPEAKが正しく動作していない可能性があります")
                    os.remove(wav_path)
                    return None
                return wav_path
            else:
                logger.error(f"WAVファイルが生成されませんでした: {wav_path}")
        except Exception as e:
            logger.error(f"VOICEPEAKファイル生成エラー: {e}")
            if os.path.exists(wav_path):
                os.remove(wav_path)
        
        return None