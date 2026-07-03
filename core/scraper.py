import feedparser
from bs4 import BeautifulSoup


def _html_to_text(value):
    """Convert RSS HTML content into plain text."""
    if not value:
        return ""

    return BeautifulSoup(value, 'html.parser').get_text(" ", strip=True)


def _scrape_technology_review():
    """Fetches AI articles from MIT Technology Review's AI topic RSS feed."""
    print("Fetching MIT Technology Review AI feed...")

    feed_url = "https://www.technologyreview.com/topic/artificial-intelligence/feed/"
    articles = []

    try:
        feed = feedparser.parse(feed_url)

        if feed.bozo:
            print(f"Warning: Feed may have issues - {feed.bozo_exception}")

        for entry in feed.entries:
            categories = [tag.term for tag in entry.get('tags', [])]

            raw_summary_html = entry.get('summary', '')
            raw_summary = _html_to_text(raw_summary_html)

            content_items = entry.get('content', [])
            raw_content_html = ''
            if content_items:
                raw_content_html = content_items[0].get('value', '')

            raw_content = _html_to_text(raw_content_html)
            if not raw_content:
                raw_content = raw_summary

            articles.append({
                'title': entry.get('title', ''),
                'url': entry.get('link', ''),
                'source': 'MIT Technology Review',
                'published_at': entry.get('published', ''),
                'tags': ','.join(categories),
                'raw_summary': raw_summary,
                'raw_content': raw_content,
            })

    except Exception as e:
        print(f"An error occurred while fetching the RSS feed: {e}")

    return articles

def scrape_all_sources():
    """
    Runs all the individual scrapers and aggregates their results.
    """
    all_articles = []
    all_articles.extend(_scrape_technology_review())
    # Add more sources here in the future

    print(f"Scraped a total of {len(all_articles)} articles.")
    return all_articles

if __name__ == '__main__':
    scraped_data = scrape_all_sources()
    for i, article in enumerate(scraped_data):
        print(f"\n{i+1}: {article['title']}")
        print(f"   URL: {article['url']}")
        print(f"   Published: {article['published_at']}")
        print(f"   Tags: {article['tags']}")
        print(f"   Summary preview: {article['raw_summary'][:180]}")
        print(f"   Content preview: {article['raw_content'][:280]}")
