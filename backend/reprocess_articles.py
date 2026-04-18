from dotenv import load_dotenv

load_dotenv(".env.dev")
from app import create_app
from app.db import db
from app.models import Article, ModelOutput
from app.tasks.nlp import _analyze
from app.tasks.ingest import strip_markdown

app = create_app()

with app.app_context():
    articles = Article.query.all()
    print(f"Reprocessing {len(articles)} articles...")

    Article.query.update({"status": "scraped"})
    db.session.commit()

    for i, article in enumerate(articles, 1):
        print(f"[{i}/{len(articles)}] Analysing: {article.title[:60]}")
        cleaned = strip_markdown(article.content)
        if cleaned != article.content:
            Article.query.filter_by(id=article.id).update({"content": cleaned})
            db.session.commit()
        result = _analyze(article.title, cleaned)

        ModelOutput.query.filter_by(
            article=article.id
        ).delete()  # delete the existing modeloutput
        db.session.add(
            ModelOutput(
                article=article.id,
                model_slug="nlp-model-v1",
                outputs=result,
            )
        )
        Article.query.filter_by(id=article.id).update({"status": "processed"})
        db.session.commit()

        print(f"  score: {result['score']} | risk: {result['risk']}")

    print("Done.")
