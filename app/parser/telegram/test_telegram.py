import asyncio

from app.db.repositories.soursec import get_source_by_url, get_active_telegram_sources, get_all_sources, delete_source
from app.parser.telegram.service import parse_telegram_source, parse_all_telegram_sources


async def main():
    count_modify_article = await parse_all_telegram_sources()

    print(count_modify_article)


asyncio.run(main())