# Handles the ingestion of news articles.
# Fetches articles from the GNews API, scrapes full content using Firecrawl,
# and triggers downstream NLP processing.
from celery import shared_task
from firecrawl import Firecrawl
from app import db
from app.models import Article, NewsOutlet
import requests
import re
import os
import hashlib
import logging
from app.tasks.nlp import run_nlp
from flask import current_app
from sqlalchemy import or_, select


logging.basicConfig(level=logging.INFO)
GNEWS_API_KEY = os.environ.get("GNEWS_API_KEY")
FIRECRAWL_API_KEY = os.environ.get("FIRECRAWL_API_KEY")
TARGET_NUM_ARTICLES = os.environ.get("TARGET_NUM_ARTICLES", 10)
firecrawl_app = Firecrawl(api_key=FIRECRAWL_API_KEY)


def scrape_article(url):
    """
    Scrapes the content of an article from a given URL using Firecrawl.

    Verifies if the article is election-adjacent based on its content and predefined topics.

    Args:
        url (str): The URL of the article to scrape.

    Returns:
        str: The extracted plain text content of the article.

    Raises:
        Exception: If the article is not determined to be election-adjacent.
    """
    logging.info(f"Scraping article at URL: {url}")
    data = firecrawl_app.scrape(
        url,
        only_main_content=True,
        max_age=172800000,
        formats=[
            {
                "type": "json",
                "schema": {
                    "type": "object",
                    "required": ["article_content", "election_adjacent"],
                    "properties": {
                        "article_content": {"type": "string"},
                        "election_adjacent": {"type": "boolean"},
                    },
                },
                "prompt": """Determine whether the following article is about elections or topics commonly central to election campaigns and political debate, such as immigration, government spending, taxation, cost of living, healthcare, crime, national security, housing, and social policy. Only mark as election-adjacent if the article is explicitly framed in a political or electoral context, not merely touching on these topics incidentally. Extract the article content only into article_content.""",
            }
        ],
    )
    if data.json["election_adjacent"] == False:
        logging.info(f"Article at URL: {url} is not election-adjacent, skipping.")
        raise Exception("Article is not election-adjacent")
    return data.json["article_content"]


def clean_content(content):
    """
    Cleans the article content snippet returned by the GNews API.

    Removes the trailing ellipsis and character count (e.g., "... [2209 chars]").

    Args:
        content (str): The raw content snippet from the API.

    Returns:
        str: The cleaned content string.
    """
    # strip off trailing ...[2209 chars] at end of each api content
    return re.sub(r"\.\.\. \[\d+ chars\]$", "", content).strip()


def strip_markdown(text):
    """
    Removes Markdown formatting from the provided text.

    Removes code blocks, inline code, images, links (keeping link text), headers,
    bold/italic markers, blockquotes, horizontal rules, and list markers.
    Also removes HTML tags and collapses multiple blank lines.

    Args:
        text (str): The Markdown-formatted text.

    Returns:
        str: The plain text version of the input.
    """
    # Remove fenced code blocks
    text = re.sub(r"```[\s\S]*?```", "", text)
    # Remove inline code
    text = re.sub(r"`[^`]*`", "", text)
    # Remove images
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    # Remove links, keep link text
    text = re.sub(r"\[([^\]]*)\]\(.*?\)", r"\1", text)
    # Remove headers
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    # Remove bold/italic (*** ** * ___ __ _)
    text = re.sub(r"(\*{1,3}|_{1,3})(.*?)\1", r"\2", text)
    # Remove blockquotes
    text = re.sub(r"^>\s?", "", text, flags=re.MULTILINE)
    # Remove horizontal rules
    text = re.sub(r"^[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    # Remove unordered list markers
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
    # Remove ordered list markers
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Collapse multiple blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def hash_title_and_content(title, content):
    """
    Generates a SHA-256 hash for the given title and content.

    Used to uniquely identify articles and prevent duplicate ingestion.

    Args:
        title (str): The article title.
        content (str): The article content (usually a cleaned snippet).

    Returns:
        str: The hex-encoded SHA-256 hash.
    """
    combined = title + content
    return hashlib.sha256(combined.encode()).hexdigest()


@shared_task
def ingest_data():
    """
    Celery task to ingest new articles from the GNews API.

    Iteratively fetches articles matching election-related keywords, checks for
    duplicates in the database, scrapes full content for new articles,
    and triggers downstream NLP processing.
    """
    target_new_articles = int(TARGET_NUM_ARTICLES)
    added_count = 0
    page = 1
    max_pages = 10  # upper limit to prevent infinite loop in case of issues with API or lack of articles in GNEWS API

    while added_count < target_new_articles:
        if page > max_pages:
            logging.warning(
                f"Reached maximum page limit of {max_pages} with only {added_count} new articles added. Stopping ingestion."
            )
            break
        try:
            response = requests.get(
                f"https://gnews.io/api/v4/search",
                params={
                    "q": "election OR voting OR campaign OR referendum OR immigration OR asylum OR government OR budget OR taxation OR inflation OR housing OR healthcare OR medicare OR crime OR policing OR defence OR military",
                    "apikey": GNEWS_API_KEY,
                    "lang": "en",
                    "max": 10,
                    "page": page,
                },
            )
            data = response.json()
            if "error" in data.keys():
                raise Exception(data["error"])
        except Exception as e:
            logging.error(f"Error occurred while fetching articles from GNews API: {e}")
            return

        articles = data.get("articles", [])
        if not articles:
            logging.info(
                f"No more articles returned by GNews on page {page}. "
                f"Stopping with {added_count} new articles added."
            )
            break

        logging.info(f"Fetched {len(articles)} articles from GNews API on page {page}.")

        for article in articles:
            if added_count >= target_new_articles:
                break

            url = article["url"]
            title = article["title"]
            date_of_article = article["publishedAt"]
            api_content = article["content"]
            logging.info(f"Processing article title:{title} url:{url}")
            cleaned_content = " ".join(
                clean_content(api_content).lower().split()[:200]
            )  # use first 200 chars of content, lowercase, and normalize whitespace for hashing
            cleaned_title = " ".join(
                title.lower().split()
            )  # lowercase and normalize whitespace for hashing
            source_id = article["source"]["id"]
            article_hash = hash_title_and_content(cleaned_title, cleaned_content)
            logging.info("Generated hash for article: %s", article_hash)
            existing = db.session.execute(
                select(Article).where(
                    or_(Article.hash == article_hash, Article.title == title)
                )
            ).scalar()
            if existing:
                logging.info("Article already exists, skipping.")
                logging.info(f"title:{title} url:{url}")
                continue
            try:
                scraped_content = scrape_article(url)
            except Exception as e:
                logging.error(f"Error occurred while scraping article: {e}")
                continue
            scraped_content = strip_markdown(scraped_content)
            logging.info(f"Successfully scraped article URL: {url}")
            source_name = article["source"]["name"]
            source_country = article["source"].get("country", "unknown")
            outlet = db.session.get(NewsOutlet, source_id)
            if not outlet:
                outlet = NewsOutlet(
                    id=source_id, name=source_name, country=source_country
                )
                db.session.add(outlet)
                db.session.commit()
                logging.info(
                    f"Added new news outlet to database: {source_name} ({source_id})"
                )
            new_article = Article(
                title=title,
                content=scraped_content,
                url=url,
                date=date_of_article,
                hash=article_hash,
                news_outlet=source_id,
                status="scraped",
            )
            db.session.add(new_article)
            db.session.commit()
            added_count += 1
            logging.info(
                f"Added new article to database: {title} "
                f"({added_count}/{target_new_articles})"
            )
            article_id = new_article.id
            # add job to NLP queue to process article
            run_nlp.apply_async(args=[article_id], queue="nlp")
            logging.info(f"Added NLP processing job for article ID: {article_id}")

        page += 1

    logging.info(
        f"Ingestion completed. Added {added_count} new articles "
        f"(target was {target_new_articles})."
    )
