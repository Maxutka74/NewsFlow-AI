import httpx

from app.core.config import API_SECRET_KEY


class ApiClient:
    def __init__(self):
        self.client = httpx.AsyncClient(base_url='http://127.0.0.1:8000')

    async def close(self):
        await self.client.aclose()

    async def add_source(self, url: str):
        type_url = 'website'

        if url.startswith('https://t.me/') or url.startswith('@'):
            type_url = 'telegram'

        response = await self.client.post(
            url='/sources',
            json={
                'url': url,
                'type': type_url,
            },
        )

        return response

    async def get_articles(self):
        response = await self.client.get(
            url='/articles',
        )

        return response

    async def run_telegram_parser(self):
        response = await self.client.post(
            url='/parser/telegram/run',
            headers={
                'x-api-key': API_SECRET_KEY
            },
            timeout=120
        )
        response.raise_for_status()
        data = response.json()

        return data