import os
import asyncio
import logging

import discord

from src.bot.text_processor import TextProcessor
from src.controllers.voiceroid import VoiceroidController

logger = logging.getLogger(__name__)


class SpeechService:
    """音声の生成・再生・ストリーミングを担当するクラス"""

    def __init__(self, voiceroid: VoiceroidController) -> None:
        self._voiceroid = voiceroid

    # --- 再生ユーティリティ ---

    async def _play_and_wait(self, vc: discord.VoiceClient, wav_path: str) -> None:
        """イベントベースで再生完了を待機（ポーリングより高速）"""
        ffmpeg_path = os.getenv('FFMPEG_PATH', 'ffmpeg')
        loop = asyncio.get_event_loop()
        done = asyncio.Event()

        def _after(error: Exception | None) -> None:
            if error:
                logger.error(f"再生エラー: {error}")
            loop.call_soon_threadsafe(done.set)

        source = discord.FFmpegPCMAudio(wav_path, executable=ffmpeg_path)
        vc.play(source, after=_after)
        await done.wait()

    # --- 音声生成 + 再生 ---

    async def _generate_wav(self, text: str, emotion: str) -> str | None:
        """VoiceroidControllerをスレッドプールで呼び出し、WAVパスを返す"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._voiceroid.create_voice_file, text, emotion,
        )

    async def _play_and_cleanup(self, vc: discord.VoiceClient, wav_path: str | None,
                                label: str = "") -> None:
        """WAVファイルを再生して削除。ファイルが無い場合は警告ログを出す"""
        if wav_path and os.path.exists(wav_path):
            logger.info(f"再生: {wav_path} {label}")
            await self._play_and_wait(vc, wav_path)
            os.remove(wav_path)
        else:
            logger.warning(f"WAVファイル生成失敗 {label}")

    async def generate_and_play(self, vc: discord.VoiceClient,
                                text: str, emotion: str) -> None:
        """文単位ストリーミング: 最初の文を即再生し、次の文を並列生成"""
        sentences = TextProcessor.split_sentences(text)
        loop = asyncio.get_event_loop()

        if len(sentences) <= 1:
            wav_path = await self._generate_wav(text, emotion)
            await self._play_and_cleanup(vc, wav_path, f"(emotion={emotion})")
            return

        logger.info(f"ストリーミング再生: {len(sentences)}文に分割 (emotion={emotion})")

        next_wav_future = loop.run_in_executor(
            None, self._voiceroid.create_voice_file, sentences[0], emotion,
        )

        for i in range(len(sentences)):
            wav_path = await next_wav_future

            if i + 1 < len(sentences):
                next_wav_future = loop.run_in_executor(
                    None, self._voiceroid.create_voice_file, sentences[i + 1], emotion,
                )

            await self._play_and_cleanup(
                vc, wav_path, f"[{i + 1}/{len(sentences)}]",
            )

    async def handle_mention_speech(self, vc: discord.VoiceClient,
                                    clean_content: str, answer_text: str) -> None:
        """メンション応答: 聞き返し即再生 + 回答ストリーミング再生"""
        re_ask = f"えーっと、{clean_content}？"

        wav_path = await self._generate_wav(re_ask, "teto-low-key")
        await self._play_and_cleanup(vc, wav_path, "(メンション応答A)")

        await asyncio.sleep(0.3)

        await self.generate_and_play(vc, answer_text, "teto-sweet")
