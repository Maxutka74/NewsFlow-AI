import logging

from app.db.repositories.articles import create_article
from app.db.repositories.soursec import get_active_telegram_sources
from app.models.article import Article
from app.parser.telegram.client import TelegramParserClient

logger = logging.getLogger(__name__)

async def parse_telegram_source(source: dict):
    url_source = source['url']

    if url_source.startswith('https://t.me/'):
        current_url = '@' + url_source.removeprefix('https://t.me/').strip('/')
    else:
        current_url = url_source


    id_source = str(source['_id'])

    telegram_client = TelegramParserClient()

    unique_source = 0

    try:
        await telegram_client.connect()

        data = await telegram_client.parse_messages(current_url, id_source, 5)

        for article in data:
            article_model = Article(**article)
            article_id = await create_article(article_model)

            if article_id is not None:
                unique_source += 1

    finally:
        await telegram_client.disconnect()

    return unique_source

async def parse_all_telegram_sources():
    sources = await get_active_telegram_sources()

    count_new_article = 0
    for source in sources:
        try:
            article = await parse_telegram_source(source)

            count_new_article += article
        except Exception:
            logger.exception('Error while parsing telegram source: ', source['url'])


    return count_new_article