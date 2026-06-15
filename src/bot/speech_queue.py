import asyncio
import logging
from typing import TYPE_CHECKING

import discord

if TYPE_CHECKING:
    from src.bot.speech_service import SpeechService

logger = logging.getLogger(__name__)

# キューアイテムの型: (メッセージ種別, VoiceClient, データ)
QueueItem = tuple[str, discord.VoiceClient, tuple]


class SpeechQueueManager:
    """音声キューの管理とワーカー処理を担当するクラス"""

    def __init__(self, speech_service: "SpeechService") -> None:
        self._speech_service = speech_service
        self._queue: asyncio.Queue[QueueItem] | None = None
        self._worker_task: asyncio.Task | None = None

    def start(self) -> None:
        """キューとワーカータスクを初期化して起動する"""
        self._queue = asyncio.Queue()
        self._worker_task = asyncio.create_task(self._worker())

    async def enqueue(self, item: QueueItem) -> None:
        """キューにアイテムを追加する"""
        if self._queue is None:
            raise RuntimeError("SpeechQueueManager が未初期化です。start() を先に呼んでください。")
        await self._queue.put(item)

    async def _worker(self) -> None:
        """キューを順番に処理し、古いメッセージはスキップ"""
        while True:
            try:
                item = await self._queue.get()

                # キューに新しいアイテムがあれば古いものを破棄
                while not self._queue.empty():
                    try:
                        item = self._queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break

                msg_type, vc, data = item

                if not vc or not vc.is_connected():
                    continue

                if vc.is_playing():
                    vc.stop()

                if msg_type == "normal":
                    text, emotion = data
                    await self._speech_service.generate_and_play(vc, text, emotion)
                elif msg_type == "mention":
                    clean_content, answer_text = data
                    await self._speech_service.handle_mention_speech(
                        vc, clean_content, answer_text,
                    )

            except Exception as e:
                logger.error(f"Speech worker error: {e}")
