from app.db import global_engine, db
from app.models import Article, NewsOutlet, ModelOutput
from sqlalchemy import text
from datetime import datetime

"""
    This is just an example function which gets a list of all articles
    in the database as if in the search format
"""
def get_all_articles():
    """
    outlet = NewsOutlet(id=5, name='fox', country="australia")
    db.session.add(outlet)
    db.session.commit()
    new_article = Article(
        title="Dummy Article",
        content="The quick brown fox jumps over the lazy dog",
        url="https://happybirthday.com.au",
        hash="4",
        news_outlet=5,
        status="scraped",
    )
    db.session.add(new_article)
    db.session.commit()
    """
    with global_engine.connect() as conn:
        query = text(   "SELECT a.id, a.title, a.topic, 0, o.name " \
                        "FROM articles a " \
                        "JOIN news_outlets o " \
                        "ON a.news_outlet = o.id"
        )
        print(query)
        exe = conn.execute(query)
        result = exe.fetchall()
        return result
    return None

def search_articles(search_query):
    with global_engine.connect() as conn:
        query = text(   "SELECT a.id, a.title, a.topic, m.outputs, o.name " \
                        "FROM articles a " \
                        "JOIN news_outlets o ON a.news_outlet = o.id " \
                        "JOIN model_outputs m ON m.article = a.id " \
                        "WHERE LOWER(a.title) LIKE :query " \
                        "OR LOWER(a.content) LIKE :query " \
                        "OR LOWER(a.topic) LIKE :query " \
                        "OR LOWER(o.name) LIKE :query"
        )
        exe = conn.execute(query, {"query": "%" + search_query.lower() + "%"})
        result = []
        for row in exe:
            result.append({
                "id": row[0],
                "title": row[1],
                "topic": row[2],
                "score": row[3],
                "news_outlet": row[4]
            })
        return result
    return None


def get_article(article_id):
    with global_engine.connect() as conn:
        query = text(   "SELECT a.title, a.url, a.topic, 0, a.content, a.llm_report, m.outputs, o.name " \
                        "FROM articles a " \
                        "JOIN news_outlets o ON a.news_outlet = o.id " \
                        "JOIN model_outputs m ON m.article = a.id " \
                        "WHERE a.id = :article_id")
        print(query)    
        exe = conn.execute(query, {"article_id": article_id})
        result = None
        try:
            result = exe.one()
        except:
            return None
        result = {
            "title": result[0],
            "url": result[1],
            "topic": result[2],
            "date": result[3],
            "content": result[4],
            "report": result[5],
            "score": result[6],
            "news_outlet": result[7]
        }
        return result
    return None