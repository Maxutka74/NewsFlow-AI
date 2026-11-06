from datetime import datetime, timezone

from telethon import TelegramClient

from app.core.config import TELEGRAM_API_ID, TELEGRAM_API_HASH


class TelegramParserClient:
    def __init__(self):
        self.client = TelegramClient(
            'newsflow_session',
            TELEGRAM_API_ID,
            TELEGRAM_API_HASH
        )

    async def connect(self):
        await self.client.start()

    async def disconnect(self):
        await self.client.disconnect()

    async def get_messages(self, channel: str, limit: int = 5):
        return await self.client.get_messages(channel, limit=limit)

    async def parse_messages(self, channel: str, source_id: str, limit: int = 5):
        posts = await self.get_messages(channel, limit)
        article = []

        for post in posts:
            if post.text.strip():
                title = post.text.strip().splitlines()[0]
                url = f"https://t.me/{channel.lstrip('@')}/{post.id}"
                content = post.text
                published_at = post.date

                article.append({
                    'source_id': source_id,
                    'title': title,
                    'url': url,
                    'content': content,
                    'published_at': published_at,
                })

        return article