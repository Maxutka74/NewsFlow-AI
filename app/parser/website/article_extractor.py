import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from trafilatura import extract, extract_metadata

from app.parser.website.client import WebsiteParserClient


def extract_article(html_content: str) -> dict:
    text = extract(html_content, output_format='txt', favor_recall=True)
    main_metadata = extract_metadata(html_content)

    if not text:
        raise ValueError("Failed to extract article content")

    return {
        'title': main_metadata.title if main_metadata else None,
        'text': text,
        'published_at': main_metadata.date if main_metadata else None,
    }

def detect_meta_redirect(html_content: str) -> str | None:
    soup = BeautifulSoup(html_content, 'html.parser')

    find_redirect = soup.find('meta', attrs={'http-equiv': 'refresh'})

    if not find_redirect:
        return None

    value_atribute = find_redirect.get('content')

    if not value_atribute:
        return None

    url = re.search(
        r"url\s*=\s*(.+)",
        value_atribute,
        re.IGNORECASE
    )

    if not url:
        return None

    return url.group(1).strip(" '\"") or None

async def fetch_article_html(client: WebsiteParserClient, url: str, max_redirects: int = 3) -> str:
    visited = set()

    for attempt in range(max_redirects + 1):
        if url in visited:
            raise ValueError('Redirect loop detected')

        visited.add(url)

        content = await client.get_page(url)

        redirect_url = detect_meta_redirect(content)

        if not redirect_url:
            return content

        if attempt == max_redirects:
            raise ValueError('Max redirects exceeded')

        url = urljoin(url, redirect_url)