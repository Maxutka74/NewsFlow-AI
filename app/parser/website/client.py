import gzip
import io
import logging
from urllib.parse import urlsplit
from curl_cffi.requests import AsyncSession

from curl_cffi.requests.exceptions import (
    RequestException,
    Timeout,
    HTTPError,
)

logger = logging.getLogger(__name__)

class WebsiteParserClient:
    def __init__(self):
        self.client = AsyncSession(impersonate='chrome', timeout=40.0)

    async def disconnect(self):
        await self.client.close()

    async def get_page(self, url: str):
        if not isinstance(url, str):
            raise TypeError("URL must be a string")

        if not url.startswith("https://"):
            raise ValueError("URL must start with 'https://'")

        parsed_url = urlsplit(url)

        if parsed_url.hostname is None or parsed_url.port not in (443, None) or parsed_url.username is not None or parsed_url.password is not None:
            raise ValueError("Invalid URL")

        try:
            response = await self.client.get(url, allow_redirects=False, stream=True)
            try:
                response.raise_for_status()

                max_size = 10 * 1024 * 1024
                content = bytearray()

                async for chunk in response.aiter_content():
                    content.extend(chunk)

                    if len(content) > max_size:
                        raise ValueError("Response exceeds 10 MB")

                if content.startswith(b'\x1f\x8b'):
                    with gzip.GzipFile(fileobj=io.BytesIO(content)) as gz:
                        new_content = gz.read(max_size + 1)

                        if len(new_content) > max_size:
                            raise ValueError("Response exceeds 10 MB")

                        content = new_content

                return content.decode(response.encoding or 'utf-8', errors='replace')
            finally:
                await response.aclose()

        except Timeout:
            logger.exception("%s timed out", url)
            raise
        except HTTPError:
            logger.exception("%s failed", url)
            raise
        except RequestException:
            logger.exception("Failed to fetch URL: %s", url)
            raise