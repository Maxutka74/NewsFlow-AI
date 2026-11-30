import feedparser

from app.parser.website.client import WebsiteParserClient


def feed_parser(feed_content: str) -> list[str]:
    urls = []

    contents = feedparser.parse(feed_content)

    for content in contents.entries:
        link = content.get('link')

        if link in urls:
            continue

        if not link:
            continue

        urls.append(link)

    return urls

async def collect_feed_urls(feed_url: str) -> list[str]:
    client = WebsiteParserClient()

    try:
        content = await client.get_page(feed_url)

        return feed_parser(content)
    finally:
        await client.disconnect()