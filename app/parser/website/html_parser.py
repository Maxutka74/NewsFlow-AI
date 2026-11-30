from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from app.parser.website.client import WebsiteParserClient
from app.parser.website.sitemap import is_article_url


def discover_html_urls(html_content: str, base_url: str) -> list[str]:
    urls = []

    soup = BeautifulSoup(html_content, 'html.parser')

    href_tags = soup.find_all('a')

    for href in href_tags:
        link = href.get('href')

        if not link:
            continue

        absolute_url = urljoin(base_url, link)

        if urlsplit(absolute_url).hostname != urlsplit(base_url).hostname:
            continue

        if not is_article_url(absolute_url):
            continue

        if absolute_url in urls:
            continue

        urls.append(absolute_url)

    return urls

async def collect_html_urls(url: str) -> list[str]:
    client = WebsiteParserClient()

    try:
        content = await client.get_page(url)

        return discover_html_urls(content, url)
    finally:
        await client.disconnect()

