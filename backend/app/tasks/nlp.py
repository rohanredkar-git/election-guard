import logging
from celery import shared_task
from app import celery_app
from app import db
from app.models import Article


@shared_task(queue="nlp")
def run_nlp(article_id):
    logging.info(f"Received NLP processing request for article ID: {article_id}")
    # TODO: place NLP processing here
    logging.info(f"Completed NLP processing for article ID: {article_id}")
    Article.query.filter_by(id=article_id).update({"status": "processed"})
    db.session.commit()
    logging.info(
        f"Updated article status for ID {article_id}: {Article.query.get(article_id).status}"
    )
