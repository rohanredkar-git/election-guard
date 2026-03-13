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
from sqlalchemy import or_


logging.basicConfig(level=logging.INFO)
GNEWS_API_KEY = os.environ.get("GNEWS_API_KEY")
FIRECRAWL_API_KEY = os.environ.get("FIRECRAWL_API_KEY")
firecrawl_app = Firecrawl(api_key=FIRECRAWL_API_KEY)


def scrape_article(url):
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
                    "required": [],
                    "properties": {"article_content": {"type": "string"}},
                },
                "prompt": "Extract only the article",
            }
        ],
    )
    return data.json["article_content"]
    


def clean_content(content):
    # strip off trailing ...[2209 chars] at end of each api content
    return re.sub(r"\.\.\. \[\d+ chars\]$", "", content).strip()


def hash_title_and_content(title, content):
    combined = title + content
    return hashlib.sha256(combined.encode()).hexdigest()

@shared_task
def ingest_data():
    try:
        response = requests.get(f"https://gnews.io/api/v4/search?q=election%20AND%20government&apikey={GNEWS_API_KEY}&lang=en&max=10")
        data = response.json()
        if "error" in data.keys():
            raise(Exception(data["error"]))
    except Exception as e:
        logging.error(f"Error occurred while fetching articles from GNews API: {e}")
        return
    logging.info(f"Fetched {len(data.get('articles', []))} articles from GNews API.")
    for article in data["articles"]:
        
        url = article["url"]
        title = article["title"]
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
        existing = Article.query.filter(
            or_(Article.hash == article_hash, Article.title == title)
        ).first()
        if existing:
            logging.info("Article already exists, skipping.")
            logging.info(f"title:{title} url:{url}")
            continue
        try:
            scraped_content = scrape_article(url)
        except Exception as e:
            logging.error(f"Error occurred while scraping article: {e}")
            continue
        logging.info(f"Successfully scraped article URL: {url}")
        source_name = article["source"]["name"]
        source_country = article["source"].get("country", "unknown")
        outlet = NewsOutlet.query.get(source_id)
        if not outlet:
            outlet = NewsOutlet(id=source_id, name=source_name, country=source_country)
            db.session.add(outlet)
            db.session.commit()
            logging.info(
                f"Added new news outlet to database: {source_name} ({source_id})"
            )
        new_article = Article(
            title=title,
            content=scraped_content,
            url=url,
            hash=article_hash,
            news_outlet=source_id,
            status="scraped",
        )
        db.session.add(new_article)
        db.session.commit()
        logging.info(f"Added new article to database: {title}")
        article_id = new_article.id
        # add job to NLP queue to process article
        run_nlp.apply_async(args=[article_id], queue="nlp")
        logging.info(f"Added NLP processing job for article ID: {article_id}")
