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

            if vc.is_playing():
                vc.stop()

            loop = asyncio.get_event_loop()

            # A. 「えーっと、〇〇？」と聞き返す
            re_ask = f"えーっと、{clean_content}？"
            wav_path1 = await loop.run_in_executor(None, self.v_ctrl.create_voice_file, re_ask, "teto-low-key")
            
            if wav_path1 and os.path.exists(wav_path1):
                ffmpeg_path = os.getenv('FFMPEG_PATH', 'ffmpeg')
                logger.info(f"メンション応答A再生: {wav_path1} (ffmpeg={ffmpeg_path})")
                source1 = discord.FFmpegPCMAudio(wav_path1, executable=ffmpeg_path)
                vc.play(source1)
                while vc.is_playing():
                    await asyncio.sleep(0.1)
                os.remove(wav_path1)
            else:
                logger.warning(f"メンション応答A: WAVファイル生成失敗 (wav_path={wav_path1})")
            
            # 考えている風の間
            await asyncio.sleep(0.8)

            # B. Geminiの回答を喋る
            wav_path2 = await loop.run_in_executor(None, self.v_ctrl.create_voice_file, answer_text, "teto-sweet")
            if wav_path2 and os.path.exists(wav_path2):
                ffmpeg_path = os.getenv('FFMPEG_PATH', 'ffmpeg')
                logger.info(f"メンション応答B再生: {wav_path2} (ffmpeg={ffmpeg_path})")
                source2 = discord.FFmpegPCMAudio(wav_path2, executable=ffmpeg_path)
                vc.play(source2)
                while vc.is_playing():
                    await asyncio.sleep(0.1)
                os.remove(wav_path2)
            else:
                logger.warning(f"メンション応答B: WAVファイル生成失敗 (wav_path={wav_path2})")

            return

        # --- 2. 通常のテキストチャンネル読み上げ ---
        if message.guild and vc:
            text_to_speak = message.content
 
            # 感情分析
            loop = asyncio.get_event_loop()
            emotion = await loop.run_in_executor(None, get_teto_emotion, text_to_speak)
 
            # URLが含まれている場合はGeminiで要約
            if re.search(self.url_pattern, text_to_speak):
                text_to_speak = await self.gemini.get_summary(text_to_speak)
            
            if vc.is_playing():
                vc.stop()
 
            # VOICEPEAKで音声ファイルを生成
            wav_path = await loop.run_in_executor(None, self.v_ctrl.create_voice_file, text_to_speak, emotion)
            
            if wav_path and os.path.exists(wav_path):
                ffmpeg_path = os.getenv('FFMPEG_PATH', 'ffmpeg')
                logger.info(f"読み上げ再生: {wav_path} (ffmpeg={ffmpeg_path}, emotion={emotion})")
                source = discord.FFmpegPCMAudio(wav_path, executable=ffmpeg_path)
                vc.play(source)
                while vc.is_playing():
                    await asyncio.sleep(0.1)
                os.remove(wav_path)
            else:
                logger.warning(f"読み上げ: WAVファイル生成失敗 (wav_path={wav_path}, emotion={emotion})")
        
        await self.process_commands(message)

    async def on_ready(self):
        logger.info(f"Bot起動完了: {self.user} (FFMPEG_PATH={os.getenv('FFMPEG_PATH', 'ffmpeg')})")

    async def setup_hook(self):
        await self.add_cog(VoiceCog(self))
        MY_GUILD = discord.Object(id=973562119301787650)
        self.tree.copy_global_to(guild=MY_GUILD)
        await self.tree.sync(guild=MY_GUILD)