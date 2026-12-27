import logging
from pymongo.errors import AutoReconnect
from telethon.errors import ServerError

from app.db.repositories.articles import create_article
from app.db.repositories.soursec import get_active_telegram_sources
from app.models.article import Article
from app.parser.telegram.client import TelegramParserClient

logger = logging.getLogger(__name__)

async def collect_telegram_articles():
    telegram_client = TelegramParserClient()

    try:
        await telegram_client.connect()

        active_sourse = await get_active_telegram_sources()

        for source in active_sourse:
            try:
                url_channel = source['url']
                name_channel = url_channel.rstrip('/').split('/')[-1]
                channel_id = str(source['_id'])

                parser_posts = await telegram_client.parse_messages(name_channel, channel_id, limit=5)

                for parser_post in parser_posts:
                    try:
                        article = Article(**parser_post)

                        await create_article(article)

                    except AutoReconnect:
                        raise

                    except Exception:
                        logger.exception(
                            "Failed to process Telegram article: %s",
                            parser_post.get('url')
                        )

            except (AutoReconnect, ConnectionError, TimeoutError, ServerError):
                raise

            except Exception:
                logger.exception(
                    "Failed to parse Telegram channel: %s",
                    source.get('url')
                )

    except Exception:
        logger.exception("Telegram article collection failed")

    finally:
        await telegram_client.disconnect()

