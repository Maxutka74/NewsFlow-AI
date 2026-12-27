import logging
from datetime import datetime
from pymongo.errors import AutoReconnect

from app.db.repositories.articles import create_article
from app.db.repositories.soursec import get_active_website_sources
from app.models.article import Article
from app.parser.website.exceptions import RETRYABLE_WEBSITE_ERRORS
from app.parser.website.parser import parse_website

logger = logging.getLogger(__name__)

async def collect_website_articles():
    active_websites = await get_active_website_sources()

    for website in active_websites:
        try:
            parser_websites = await parse_website(website['url'], max_articles=10)

            for parser_website in parser_websites:
                try:
                    article = {
                        'source_id': str(website['_id']),
                        'url': parser_website['url'],
                        'title': parser_website['title'],
                        'content': parser_website['text'],
                        'published_at': datetime.fromisoformat(parser_website['published_at'])
                    }

                    new_article = Article(**article)

                    await create_article(new_article)

                except AutoReconnect:
                    raise

                except Exception:
                    logger.exception(
                        "Failed to process website article: %s",
                        parser_website.get('url')
                    )

        except (AutoReconnect, *RETRYABLE_WEBSITE_ERRORS):
            raise

        except Exception:
            logger.exception(
                "Failed to parse website: %s",
                website.get('url')
            )