import logging
from celery import shared_task
from app import celery_app
from app import db
from app.models import Article, ModelOutput
from textblob import TextBlob

@shared_task(queue="nlp")
def run_nlp(article_id):
    logging.info(f"Received NLP processing request for article ID: {article_id}")
    article = Article.query.filter_by(id=article_id).first()
    logging.info(f"Article title: {article.title}")
    pattern_blob = TextBlob(article.content)
    sentiment = pattern_blob.sentiment
    score = 100 - int((abs(sentiment.polarity)*0.4 + abs(sentiment.subjectivity)*0.6 )* 100)
    output_object = {"score":score}
    logging.info(f"Saving output:{output_object} to database")
    model_output = ModelOutput(article=article_id,model_slug="textblob-model",outputs=output_object)
    db.session.add(model_output)
    logging.info(f"Completed NLP processing for article ID: {article_id}")
    Article.query.filter_by(id=article_id).update({"status": "processed"})
    db.session.commit()
    logging.info(
        f"Updated article status for ID {article_id}: {Article.query.get(article_id).status}"
    )
