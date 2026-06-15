import os
import re
import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands

from src.bot.gemini import GeminiSummarizer
from src.bot.emotion_analyzer import get_teto_emotion
from src.bot.text_processor import TextProcessor
from src.bot.speech_service import SpeechService
from src.bot.speech_queue import SpeechQueueManager
from src.controllers.voiceroid import VoiceroidController

logger = logging.getLogger(__name__)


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
            await interaction.response.send_message(
                "ボイスチャンネルに入ってから呼んでね。", ephemeral=True,
            )


# --- Botの本体クラス ---
class MyBot(commands.Bot):
    """各サービスに処理を委譲するオーケストレーター"""

    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

        # サービスの初期化（依存性注入）
        voiceroid = VoiceroidController()
        self._gemini = GeminiSummarizer(api_key=os.getenv('GEMINI_API_KEY'))
        self._speech_service = SpeechService(voiceroid)
        self._speech_queue = SpeechQueueManager(self._speech_service)

    # --- イベントハンドラ ---

    async def setup_hook(self) -> None:
        self._speech_queue.start()

        await self.add_cog(VoiceCog(self))
        MY_GUILD = discord.Object(id=973562119301787650)
        self.tree.copy_global_to(guild=MY_GUILD)
        await self.tree.sync(guild=MY_GUILD)
        logger.info("setup_hook完了: コグ登録 + コマンド同期 + 音声ワーカー起動")

    async def on_ready(self) -> None:
        logger.info(
            f"Bot起動完了: {self.user} "
            f"(FFMPEG_PATH={os.getenv('FFMPEG_PATH', 'ffmpeg')})"
        )

    async def on_message(self, message: discord.Message) -> None:
        if message.author == self.user:
            return

        vc = message.guild.voice_client

        if self.user.mentioned_in(message) and vc:
            await self._handle_mention(message, vc)
            return

        if message.guild and vc:
            await self._handle_normal_speech(message, vc)

        await self.process_commands(message)

    # --- メッセージ処理（private） ---

    async def _handle_mention(self, message: discord.Message,
                              vc: discord.VoiceClient) -> None:
        """メンション時の処理: Geminiで回答を生成し、キューに追加"""
        clean_content = re.sub(
            f'<@!?{self.user.id}>', '', message.content,
        ).strip()
        if not clean_content:
            clean_content = "なにかお話して？"

        answer_text = await self._gemini.get_answer(clean_content)
        await self._speech_queue.enqueue(
            ("mention", vc, (clean_content, answer_text)),
        )

    async def _handle_normal_speech(self, message: discord.Message,
                                    vc: discord.VoiceClient) -> None:
        """通常テキスト読み上げ: 感情分析 (+URL時はGemini要約) してキューに追加"""
        text_to_speak = TextProcessor.truncate(message.content)
        loop = asyncio.get_event_loop()

        if TextProcessor.contains_url(text_to_speak):
            emotion_task = loop.run_in_executor(None, get_teto_emotion, text_to_speak)
            summary_task = self._gemini.get_summary(text_to_speak)
            emotion, text_to_speak = await asyncio.gather(emotion_task, summary_task)
        else:
            emotion = await loop.run_in_executor(None, get_teto_emotion, text_to_speak)

        await self._speech_queue.enqueue(("normal", vc, (text_to_speak, emotion)))
