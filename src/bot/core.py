import os
import sys
# プロジェクトのルート（kikisenbot）と src フォルダを検索パスに強制登録
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.bot.gemini import GeminiSummarizer # ファイル名に合わせて調整
import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import config
import re
from src.controllers.voiceroid import VoiceroidController
from src.bot.emotion_analyzer import get_teto_emotion

# --- Cog（コグ）クラス ---
class VoiceCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # スラッシュコマンド：join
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
        
        # コントローラー類を準備
        self.v_ctrl = VoiceroidController()
        self.gemini = GeminiSummarizer(api_key=os.getenv('GEMINI_API_KEY'))
        
        # URL検知用の正規表現パターン
        self.url_pattern = r'https?://[\w/:%#\$&\?\(\)~\.=\+\-]+'
        
    async def on_message(self, message):
        if message.author == self.user:
            return

        vc = message.guild.voice_client

# --- 1. メンションされた時の特別な挙動 ---
        if self.user.mentioned_in(message) and vc:
            # メンション部分を削除して「純粋な問いかけ」だけにする
            clean_content = re.sub(f'<@!?{self.user.id}>', '', message.content).strip()
            
            # もしメンションだけで中身が空なら、デフォルトの反応にする
            if not clean_content:
                clean_content = "なにかお話して？"

            # 新しいメソッド get_answer を使用
            answer_text = await self.gemini.get_answer(clean_content)

            # 音声再生の準備
            if vc.is_playing():
                vc.stop()
            
            target_device = f'audio={config.VIRTUAL_DEVICE_NAME}'
            source = discord.FFmpegPCMAudio(target_device, executable=config.FFMPEG_PATH, before_options='-f dshow')
            vc.play(source)

            loop = asyncio.get_event_loop()

            # A. 「えーっと、〇〇？」と聞き返す
            re_ask = f"えーっと、{clean_content}？"
            await loop.run_in_executor(None, self.v_ctrl.speak, re_ask)
            
            wait_time = len(clean_content) * 0.2 + 1.5
            await asyncio.sleep(wait_time)

            # 少し間を置いてから回答（あかりちゃんが考えている風）
            await asyncio.sleep(0.8)

            # B. Geminiの回答を喋る
            await loop.run_in_executor(None, self.v_ctrl.speak, answer_text)
            
            wait_time = len(answer_text) * 0.2 + 1.5
            await asyncio.sleep(wait_time)

            # 喋り終わったらインジケーターを消す
            vc.stop()
            return

        if message.guild and vc:
            text_to_speak = message.content
 
            # ★ 感情分析（元テキストで判定）
            # 同期APIコールなのでrun_in_executorでラップしイベントループのブロックを防ぐ
            loop = asyncio.get_event_loop()
            emotion = await loop.run_in_executor(None, get_teto_emotion, text_to_speak)
 
            # 1. URLが含まれている場合はGeminiで要約
            if re.search(self.url_pattern, text_to_speak):
                text_to_speak = await self.gemini.get_summary(text_to_speak)
            
            # 2. すでに何か再生中なら止める（割り込み処理）
            if vc.is_playing():
                vc.stop()
                await asyncio.sleep(0.1)
 
            # 3. 再生用のソースを作成
            target_device = f'audio={config.VIRTUAL_DEVICE_NAME}'
            source = discord.FFmpegPCMAudio(
                target_device,
                executable=config.FFMPEG_PATH,
                before_options='-f dshow',
                options=config.FFMPEG_STREAM_OPTIONS['options']
            )
 
            # 4. 読み上げ開始
            vc.play(source)
 
            # 5. VOICEROIDに発話させる（★ emotion を渡す）
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.v_ctrl.speak, text_to_speak, emotion)
 
            # 6. 喋り終わるまで待機
            wait_time = len(text_to_speak) * 0.2 + 1.5
            await asyncio.sleep(wait_time)
 
            # 7. 再生を停止
            vc.stop()
        
        await self.process_commands(message)
        

    async def setup_hook(self):
        await self.add_cog(VoiceCog(self))
        
        # コピーしたIDをここに貼り付け（int型なのでクォーテーションは不要）
        MY_GUILD = discord.Object(id=973562119301787650) 
        
        # グローバルコマンドをこのギルドにコピーして同期
        self.tree.copy_global_to(guild=MY_GUILD)
        await self.tree.sync(guild=MY_GUILD)
        
        print("特定のサーバーに即時同期したよ！")