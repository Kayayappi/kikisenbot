import os
import sys
# プロジェクトのルート（kikisenbot）と src フォルダを検索パスに強制登録
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.bot.gemini import GeminiSummarizer 
import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import re
import logging
from src.controllers.voiceroid import VoiceroidController
from src.bot.emotion_analyzer import get_teto_emotion

logger = logging.getLogger(__name__)

# 読み上げテキストの最大文字数（長文のVOICEPEAK生成時間を抑制）
MAX_SPEAK_LENGTH = 100

# --- Cog（コグ）クラス ---
class VoiceCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="join", description="ボイスチャンネルに接続します")
    async def join(self, interaction: discord.Interaction):
        if interaction.user.voice:
            await interaction.user.voice.channel.connect()
            await interaction.response.send_message("接続したよ！テキスト読み上げるよ～！")
        else:
            await interaction.response.send_message("ボイスチャンネルに入ってから呼んでね。", ephemeral=True)


# --- Botの本体クラス ---
class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        
        self.v_ctrl = VoiceroidController()
        self.gemini = GeminiSummarizer(api_key=os.getenv('GEMINI_API_KEY'))
        self.url_pattern = r'https?://[\w/:%#\$&\?\(\)~\.=\+\-]+'
        self._speech_queue: asyncio.Queue | None = None
        self._speech_worker_task: asyncio.Task | None = None

    # --- ユーティリティ ---

    async def _play_and_wait(self, vc: discord.VoiceClient, wav_path: str) -> None:
        """イベントベースで再生完了を待機（ポーリングより高速）"""
        ffmpeg_path = os.getenv('FFMPEG_PATH', 'ffmpeg')
        done = asyncio.Event()

        def _after(error):
            if error:
                logger.error(f"再生エラー: {error}")
            self.loop.call_soon_threadsafe(done.set)

        source = discord.FFmpegPCMAudio(wav_path, executable=ffmpeg_path)
        vc.play(source, after=_after)
        await done.wait()

    @staticmethod
    def _truncate(text: str) -> str:
        """長文を切り詰めてVOICEPEAK生成時間を短縮"""
        if len(text) > MAX_SPEAK_LENGTH:
            return text[:MAX_SPEAK_LENGTH] + "、以下略"
        return text

    # --- 音声キュー ---

    async def _speech_worker(self):
        """キューを順番に処理し、古いメッセージはスキップ"""
        while True:
            try:
                item = await self._speech_queue.get()

                # キューに新しいアイテムがあれば古いものを破棄
                while not self._speech_queue.empty():
                    try:
                        item = self._speech_queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break

                msg_type, vc, data = item

                if not vc or not vc.is_connected():
                    continue

                if vc.is_playing():
                    vc.stop()

                if msg_type == "normal":
                    text, emotion = data
                    await self._generate_and_play(vc, text, emotion)
                elif msg_type == "mention":
                    clean_content, answer_text = data
                    await self._handle_mention_speech(vc, clean_content, answer_text)

            except Exception as e:
                logger.error(f"Speech worker error: {e}")

    async def _generate_and_play(self, vc: discord.VoiceClient, text: str, emotion: str):
        """音声ファイルを生成して再生"""
        loop = asyncio.get_event_loop()
        wav_path = await loop.run_in_executor(
            None, self.v_ctrl.create_voice_file, text, emotion
        )

        if wav_path and os.path.exists(wav_path):
            logger.info(f"読み上げ再生: {wav_path} (emotion={emotion})")
            await self._play_and_wait(vc, wav_path)
            os.remove(wav_path)
        else:
            logger.warning(f"読み上げ: WAVファイル生成失敗 (emotion={emotion})")

    async def _handle_mention_speech(self, vc, clean_content, answer_text):
        """メンション応答: 2つの音声を並列生成して高速化"""
        loop = asyncio.get_event_loop()

        re_ask = f"えーっと、{clean_content}？"

        # 2つのVOICEPEAK呼び出しを同時に開始
        wav_future_1 = loop.run_in_executor(
            None, self.v_ctrl.create_voice_file, re_ask, "teto-low-key"
        )
        wav_future_2 = loop.run_in_executor(
            None, self.v_ctrl.create_voice_file, answer_text, "teto-sweet"
        )

        # 聞き返し音声が先に完成 → 再生
        wav_path1 = await wav_future_1

        if wav_path1 and os.path.exists(wav_path1):
            logger.info(f"メンション応答A再生: {wav_path1}")
            await self._play_and_wait(vc, wav_path1)
            os.remove(wav_path1)
        else:
            logger.warning(f"メンション応答A: WAVファイル生成失敗 (wav_path={wav_path1})")

        # 考えている風の間（0.8s→0.3sに短縮）
        await asyncio.sleep(0.3)

        # 回答音声は並列生成済みなので即再生可能
        wav_path2 = await wav_future_2
        if wav_path2 and os.path.exists(wav_path2):
            logger.info(f"メンション応答B再生: {wav_path2}")
            await self._play_and_wait(vc, wav_path2)
            os.remove(wav_path2)
        else:
            logger.warning(f"メンション応答B: WAVファイル生成失敗 (wav_path={wav_path2})")

    # --- イベントハンドラ ---

    async def on_message(self, message):
        if message.author == self.user:
            return

        vc = message.guild.voice_client

        # --- 1. メンションされた時の特別な挙動 ---
        if self.user.mentioned_in(message) and vc:
            clean_content = re.sub(f'<@!?{self.user.id}>', '', message.content).strip()
            if not clean_content:
                clean_content = "なにかお話して？"

            # Geminiから回答を取得
            answer_text = await self.gemini.get_answer(clean_content)

            # キューに追加（ワーカーが再生を担当）
            await self._speech_queue.put(("mention", vc, (clean_content, answer_text)))
            return

        # --- 2. 通常のテキストチャンネル読み上げ ---
        if message.guild and vc:
            text_to_speak = self._truncate(message.content)

            loop = asyncio.get_event_loop()

            # URL含有時: 感情分析とGemini要約を並列実行
            if re.search(self.url_pattern, text_to_speak):
                emotion_task = loop.run_in_executor(None, get_teto_emotion, text_to_speak)
                summary_task = self.gemini.get_summary(text_to_speak)
                emotion, text_to_speak = await asyncio.gather(emotion_task, summary_task)
            else:
                emotion = await loop.run_in_executor(None, get_teto_emotion, text_to_speak)

            # キューに追加（ワーカーが再生を担当）
            await self._speech_queue.put(("normal", vc, (text_to_speak, emotion)))

        await self.process_commands(message)

    async def on_ready(self):
        logger.info(f"Bot起動完了: {self.user} (FFMPEG_PATH={os.getenv('FFMPEG_PATH', 'ffmpeg')})")

    async def setup_hook(self):
        # 音声キューとワーカーを初期化
        self._speech_queue = asyncio.Queue()
        self._speech_worker_task = asyncio.create_task(self._speech_worker())

        await self.add_cog(VoiceCog(self))
        MY_GUILD = discord.Object(id=973562119301787650)
        self.tree.copy_global_to(guild=MY_GUILD)
        await self.tree.sync(guild=MY_GUILD)
        logger.info("setup_hook完了: コグ登録 + コマンド同期 + 音声ワーカー起動")
