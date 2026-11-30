import logging
from urllib.parse import urljoin

import feedparser
from bs4 import BeautifulSoup

from app.parser.website.client import WebsiteParserClient

from curl_cffi.requests.exceptions import (
    HTTPError,
    RequestException
)

logger = logging.getLogger(__name__)

async def detector(url):
    rss_path = [
        '/rss/',
        '/rss.xml',
        '/feed/',
        '/feed.xml',
        '/atom.xml',
        '/rss',
    ]

    client = WebsiteParserClient()
    feeds = []

    try:
        try:
            result = await client.get_page(url)
            soup = BeautifulSoup(result, 'html.parser')

            tags = soup.find_all('link', rel='alternate')

            for tag in tags:
                feed_type = tag.get('type')

                if feed_type in  ('application/rss+xml', 'application/atom+xml'):
                    href = tag.get('href')

                    if not href:
                        continue

                    absolute_url = urljoin(url, href)
                    feeds.append(absolute_url)

        except (RequestException, ValueError):
            logger.warning("Failed to detect RSS: %s", url)

        if not feeds:
            for path in rss_path:
                rss_url = urljoin(url, path)

                try:
                    rss_content = await client.get_page(rss_url)
                    parse_feed = feedparser.parse(rss_content)

                    if parse_feed.entries and rss_url not in feeds:
                        feeds.append(rss_url)
                        break
                except (RequestException, ValueError):
                    logger.warning("RSS unavailable: %s", rss_url)
    finally:
        await client.disconnect()

    return feeds

async def detect_sitemaps(url):
    client = WebsiteParserClient()
    find_url = urljoin(url, '/robots.txt')

    try:
        result = await client.get_page(find_url)

        lines = result.splitlines()

        sitemap_urls = []
        for line in lines:
            if not line.strip().lower().startswith('sitemap:'):
                continue

            sitemap_url = line.split(':', 1)[1].strip()

            if sitemap_url:
                sitemap_urls.append(sitemap_url)

    except HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return []
        raise

    finally:
        await client.disconnect()

    return sitemap_urls
