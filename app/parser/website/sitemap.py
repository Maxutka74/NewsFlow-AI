import logging
import re
from datetime import date, timedelta, datetime
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from app.parser.website.exceptions import RETRYABLE_WEBSITE_ERRORS
from app.parser.website.client import WebsiteParserClient

from curl_cffi.requests.exceptions import (
    RequestException,
)

logger = logging.getLogger(__name__)

def parse_sitemap(xml_content: str):
    namespace = {
        'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9',
        'news': 'http://www.google.com/schemas/sitemap-news/0.9',
    }

    articles = []
    sitemaps = []

    try:
        root = ET.fromstring(xml_content)
        tag_name = root.tag.split('}')[-1]
    except ET.ParseError:
        return {'type': 'invalid', 'urls': [], 'articles': [], 'sitemaps': []}

    if tag_name == 'urlset':
        urls = root.findall('.//sm:url', namespace)
    elif tag_name == 'sitemapindex':
        urls = root.findall('.//sm:sitemap', namespace)
    else:
        return {'type': 'invalid', 'urls': [], 'articles': [], 'sitemaps': []}

    url_list = []

    for url in urls:
        if tag_name == 'urlset':
            loc = url.findtext('sm:loc', namespaces=namespace)
            lastmod = url.findtext('sm:lastmod', namespaces=namespace)
            publication_date = url.findtext('news:news/news:publication_date', namespaces=namespace)
            title = url.findtext('news:news/news:title', namespaces=namespace)

            if loc and loc.strip():
                url_list.append(loc.strip())

                articles.append(
                    {
                        'url': loc.strip(),
                        'lastmod': lastmod,
                        'publication_date': publication_date,
                        'title': title,
                    }
                )

        else:
            loc = url.findtext('sm:loc', namespaces=namespace)
            lastmod = url.findtext('sm:lastmod', namespaces=namespace)

            if loc and loc.strip():
                url_list.append(loc.strip())

                sitemaps.append({
                    'url': loc.strip(),
                    'lastmod': lastmod,
                })

    return {
        'type': tag_name,
        'urls': url_list,
        'articles': articles,
        'sitemaps': sitemaps,
    }

def is_article_url(url: str) -> bool:
    path_article = urlsplit(url).path.lower()
    return path_article not in ('', '/') and not bool(re.search( r"\.(?:jpg|jpeg|png|gif|webp|svg|pdf|css|js|xml|zip|mp4|mp3)$", path_article))


async def collect_sitemap_urls(sitemap_url: str, max_depth: int = 3, max_sitemaps: int = 20, max_urls: int = 500):
    visited = set()
    article_urls = []

    retryable_errors = None

    client = WebsiteParserClient()

    try:

        async def crawl(url, depth):
            nonlocal retryable_errors
            if (len(visited) >= max_sitemaps) or (len(article_urls) >= max_urls) or (depth > max_depth or url in visited):
                return

            visited.add(url)
            try:
                data = await client.get_page(url)

                result = parse_sitemap(data)

            except RETRYABLE_WEBSITE_ERRORS as exc:
                retryable_errors = exc
                logger.warning("Temporary sitemap error: %s", url)
                return

            except (RequestException, ValueError) as exc:
                logger.warning("Error crawling %s: %s", url, exc)
                return

            remaining = max_urls - len(article_urls)

            if result['type'] == 'urlset':
                article_urls.extend([res['url'] for res in sorted(result['articles'], key=sitemap_article_priority) if is_article_url(res['url'])][:remaining])
            elif result['type'] == 'sitemapindex':
                for child_sitemap in sorted(result['sitemaps'], key=sitemap_index_priority):
                    child_url = child_sitemap['url']

                    if len(visited) >= max_sitemaps:
                        break

                    if len(article_urls) >= max_urls:
                        break

                    await crawl(child_url, depth + 1)

        await crawl(sitemap_url, 0)
    finally:
        await client.disconnect()

    if not article_urls and retryable_errors is not None:
        raise retryable_errors

    return article_urls

def sitemap_priority(url: str) -> int:
    keywords = {
        ('video', 'playlist', 'pogoda', 'weather'): 4,
        ('amp', 'rubric', 'category'): 3,
        ('news', 'google'): 0,
        ('article', 'post'): 1,
    }

    url = url.lower()

    for words, priority in keywords.items():
        if (any(word in url for word in words)):
            return priority

    return 2

def sitemap_article_priority(article: dict) -> int:
    today = date.today()
    min_date = today - timedelta(days=1)

    publication_date = article.get('publication_date')
    title = article.get('title')
    lastmod = article.get('lastmod')

    if publication_date:
        try:
            published = date.fromisoformat(publication_date[:10])

            if min_date <= published <= today:
                return 0

            return 4

        except ValueError:
            pass

    if lastmod:
        try:
            last_published = date.fromisoformat(lastmod[:10])

            if min_date <= last_published <= today:
                return 1

        except ValueError:
            pass

    if publication_date:
        return 0
    if title:
        return 1
    if lastmod:
        return 2

    return 3

def sitemap_index_priority(sitemap: dict) -> tuple[int, float]:
    url = sitemap.get('url')
    lastmod = sitemap.get('lastmod')

    priority = sitemap_priority(url)
    date_priority = float('inf')

    if lastmod:
        try:
            change_lastmod = datetime.fromisoformat(lastmod)
            date_priority = -change_lastmod.timestamp()
        except ValueError:
            pass

    return priority, date_priority


