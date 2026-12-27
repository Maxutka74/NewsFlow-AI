import asyncio
import logging
from asyncio import Semaphore
from datetime import date, timedelta

from app.parser.website.article_extractor import fetch_article_html, extract_article
from app.parser.website.client import WebsiteParserClient
from app.parser.website.detector import detector, detect_sitemaps
from app.parser.website.html_parser import collect_html_urls
from app.parser.website.rss_parser import collect_feed_urls
from app.parser.website.sitemap import collect_sitemap_urls, sitemap_priority
from app.parser.website.exceptions import RETRYABLE_WEBSITE_ERRORS

logger = logging.getLogger(__name__)

async def parse_website(website_url: str, max_articles: int = 10) -> list[dict]:
    articles = []
    retryable_error = None
    semaphore = Semaphore(5)
    max_candidates = max_articles * 5
    batch_size = 5

    if max_articles <= 0:
        return articles

    find_articles_urls = await discover_articles(website_url, max_candidates)

    async def parse_with_limit(url: str):
        nonlocal retryable_error
        async with semaphore:
            try:
                parse = await parse_article(url)
                return parse

            except RETRYABLE_WEBSITE_ERRORS as exc:
                retryable_error = exc
                logger.warning("Temporary article error: %s", url)

            except Exception:
                logger.exception("Failed to parse article: %s", url)

    for index in range(0, len(find_articles_urls), batch_size):
        batch = find_articles_urls[index:index + batch_size]

        results = await asyncio.gather(*(parse_with_limit(i) for i in batch))

        for result in results:
            if result is None:
                continue

            articles.append(result)

            if len(articles) >= max_articles:
                return articles

    if not articles and retryable_error is not None:
        raise retryable_error

    return articles

async def discover_articles(website_url: str, max_urls: int = 100) -> list[str]:
    all_urls = []
    retryable_error = None

    try:
        rss_parser = await detector(website_url)

    except RETRYABLE_WEBSITE_ERRORS as exc:
        retryable_error = exc
        rss_parser = []

    except Exception:
        logger.exception("Failed to detect RSS: %s", website_url)
        rss_parser = []

    for feed_url in rss_parser:
        try:
            rss = await collect_feed_urls(feed_url)
            all_urls.extend(rss)

        except RETRYABLE_WEBSITE_ERRORS as exc:
            retryable_error = exc

        except Exception:
            logger.exception("Failed to parse RSS: %s", feed_url)

    unique_urls = list(dict.fromkeys(all_urls))

    if len(unique_urls) >= max_urls:
        return unique_urls[:max_urls]

    try:
        sitemap_parser = await detect_sitemaps(website_url)

    except RETRYABLE_WEBSITE_ERRORS as exc:
        retryable_error = exc
        sitemap_parser = []

    except Exception:
        logger.exception("Failed to detect sitemap: %s", website_url)
        sitemap_parser = []

    sort_sitemap_parser = sorted(sitemap_parser, key=sitemap_priority)

    for url in sort_sitemap_parser:
        unique_urls = list(dict.fromkeys(all_urls))
        remaining = max_urls - len(unique_urls)

        if remaining <= 0:
            return unique_urls[:max_urls]

        try:
            sitemap = await collect_sitemap_urls(url, max_urls=remaining)

            all_urls.extend(sitemap)

        except RETRYABLE_WEBSITE_ERRORS as exc:
            retryable_error = exc

        except Exception:
            logger.exception("Failed to parse sitemap: %s", url)

    unique_urls = list(dict.fromkeys(all_urls))

    if len(unique_urls) >= max_urls:
        return unique_urls[:max_urls]

    try:
        add_parser = await collect_html_urls(website_url)
        all_urls.extend(add_parser)

    except RETRYABLE_WEBSITE_ERRORS as exc:
        retryable_error = exc

    except Exception:
        logger.exception("Failed to parse HTML: %s", website_url)

    if not all_urls and retryable_error is not None:
        raise retryable_error

    return list(dict.fromkeys(all_urls))[:max_urls]

async def parse_article(url: str) -> dict:
    client = WebsiteParserClient()

    try:

        content = await fetch_article_html(client, url)

        parse_articles = extract_article(content)

        if parse_articles.get('title') is None or len(parse_articles['title']) == 0:
            raise ValueError('Title is empty')

        if len(parse_articles['text'].strip()) < 200:
            raise ValueError('Text is less than 200')

        if parse_articles.get('published_at') is None:
            raise ValueError('Published date is empty')

        published_date = date.fromisoformat(parse_articles['published_at'])
        today = date.today()
        min_date = today - timedelta(days=1)

        if published_date < min_date or published_date > today:
            raise ValueError('Published date is outside the allowed range')

        parse_articles['url'] = url

        return parse_articles

    finally:
        await client.disconnect()