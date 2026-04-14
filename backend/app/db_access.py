from app.db import global_engine, db
from app.models import Article, NewsOutlet, ModelOutput
from app.error import UsernameAlreadyTaken
from sqlalchemy import text, select
from sqlalchemy.exc import IntegrityError

"""
    This is just an example function which gets a list of all articles
    in the database as if in the search format
"""
def get_all_articles():
    with global_engine.connect() as conn:
        query = text(
            "SELECT a.id, a.title, a.topic, 0, o.name "
            "FROM articles a "
            "JOIN news_outlets o "
            "ON a.news_outlet = o.id"
        )
        print(query)
        exe = conn.execute(query)
        result = exe.fetchall()
        print(result)
        return result
    return None


def search_articles(search_query):
    with global_engine.connect() as conn:
        query = text(
            "SELECT a.id, a.title, a.topic, 0, o.name "
            "FROM articles a "
            "JOIN news_outlets o "
            "ON a.news_outlet = o.id "
            "WHERE LOWER(a.title) LIKE :query "
            "OR LOWER(a.content) LIKE :query "
            "OR LOWER(a.topic) LIKE :query "
            "OR LOWER(o.name) LIKE :query"
        )
        exe = conn.execute(query, {"query": "%" + search_query.lower() + "%"})
        result = []
        for row in exe:
            result.append(
                {
                    "id": row[0],
                    "title": row[1],
                    "topic": row[2],
                    "score": row[3],
                    "news_outlet": row[4],
                }
            )
        return result
    return None


def get_article(article_id):
    stmt = (
        select(Article, ModelOutput, NewsOutlet)
        .join(ModelOutput, Article.id == ModelOutput.article)
        .join(NewsOutlet, Article.news_outlet == NewsOutlet.id)
        .where(Article.id == article_id)
    )
    row = db.session.execute(stmt).first()
    if row is None:
        return None
    article, output, outlet = row
    return {
        "id":        article.id,
        "title":     article.title,
        "content":   article.content,
        "url":       article.url,
        "score":     output.outputs,
        "nProvider": outlet.name,
    }


def add_test_article():
    outlet = NewsOutlet(id=5, name="fox", country="australia")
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


def get_user(username):
    get_all_articles()
    with global_engine.connect() as conn:
        query = text(
            "SELECT u.id, u.password " "FROM users u " "WHERE u.username = :username"
        )
        print(query)
        exe = conn.execute(query, {"username": username})
        result = None
        try:
            result = exe.one()
        except:
            return None
        result = {"id": result[0], "password_hash": result[1]}
        return result
    return None


def get_users():
    with global_engine.connect() as conn:
        query = text("select * from users")
        print(query)
        exe = conn.execute(query)
        result = exe.fetchall()
    return result


def add_user(username, password_hash):
    with global_engine.connect() as conn:
        query = text(
            "INSERT INTO users (username, password) "
            "VALUES (:username, :password_hash) "
            "RETURNING id"
        )
        try:
            exe = conn.execute(
                query, {"username": username, "password_hash": password_hash}
            )
        except IntegrityError:
            raise UsernameAlreadyTaken

        conn.commit()
        result = exe.one()
        result = {"id": result[0]}
        return result
    return None


def add_bookmark(user_id, article_id):
    with global_engine.connect() as conn:
        query = text("INSERT INTO bookmarks " "VALUES (:user_id, :article_id)")
        print(query)
        conn.execute(query, {"user_id": user_id, "article_id": article_id})
        conn.commit()
        return True
    return False


def del_bookmark(user_id, article_id):
    with global_engine.connect() as conn:
        query = text(
            "DELETE FROM bookmarks b "
            "WHERE b.user = :user_id AND b.article = :article_id"
        )
        conn.execute(query, {"user_id": user_id, "article_id": article_id})
        conn.commit()
        return True
    return False


def get_bookmarks(user_id):
    with global_engine.connect() as conn:
        query = text(
            "SELECT b.article, a.title, a.content, o.name, mo.outputs "
            "FROM bookmarks b "
            "JOIN articles a ON b.article = a.id "
            "JOIN news_outlets o ON a.news_outlet = o.id "
            "JOIN model_outputs mo ON a.id = mo.article "
            "WHERE b.user = :user_id"
        )
        exe = conn.execute(query, {"user_id": user_id})
        result = []
        for row in exe:
            result.append(
                {
                    "id": row[0],
                    "title": row[1],
                    "content": row[2],
                    "news_outlet": row[3],
                    "score": row[4],
                }
            )
        return result
    return None


def check_bookmark(user_id, article_id):
    with global_engine.connect() as conn:
        query = text(
            "SELECT 1 FROM bookmarks "
            'WHERE "user" = :user_id AND article = :article_id'
        )
        exe = conn.execute(query, {"user_id": user_id, "article_id": article_id})
        return exe.first() is not None
