# Database access abstraction layer.
# Provides helper functions for querying and mutating database records
# related to articles, users, bookmarks, and news outlets.

from app.db import db
from app.models import Article, NewsOutlet, ModelOutput
from sqlalchemy import text, select
from sqlalchemy.exc import IntegrityError

def get_all_articles():
    """
    Retrieves a basic list of all articles with their associated news outlet name.
    
    Returns:
        list: A list of result rows containing article id, title, topic, and outlet name.
    """
    query = text(
        "SELECT a.id, a.title, a.topic, 0, o.name "
        "FROM articles a "
        "JOIN news_outlets o "
        "ON a.news_outlet = o.id"
    )
    result = db.session.execute(query).fetchall()
    return result


def search_articles(search_query):
    """
    Searches articles by title, content, topic, or outlet name.
    
    Args:
        search_query (str): The search term to match against.
        
    Returns:
        list: A list of dictionaries representing matching articles.
    """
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
    exe = db.session.execute(query, {"query": "%" + search_query.lower() + "%"})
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


def get_article(article_id):
    """
    Retrieves detailed information for a specific article, including its NLP analysis.
    
    Args:
        article_id (int): The unique ID of the article.
        
    Returns:
        dict: Detailed article data or None if not found.
    """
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
        "date":      article.date.isoformat() if article.date else None,
        "score":     output.outputs,
        "nProvider": outlet.name,
    }


def add_test_article():
    """
    Inserts a dummy news outlet and article for testing purposes.
    """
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
    """
    Retrieves a user's ID and password hash by their username.
    
    Args:
        username (str): The username to look up.
        
    Returns:
        dict: User data containing 'id' and 'password_hash' or None if not found.
    """
    query = text(
        "SELECT u.id, u.password " "FROM users u " "WHERE u.username = :username"
    )
    result = db.session.execute(query, {"username": username}).first()
    if result is None:
        return None
    return {"id": result[0], "password_hash": result[1]}


def get_users():
    """
    Retrieves a list of all users in the database.
    
    Returns:
        list: All user records.
    """
    query = text("select * from users")
    result = db.session.execute(query).fetchall()
    return result


def add_user(username, password_hash):
    """
    Creates a new user in the database.
    
    Args:
        username (str): The desired username.
        password_hash (str): The hashed password.
        
    Returns:
        dict: The new user's ID if successful, otherwise None (e.g., if duplicate).
    """
    query = text(
        "INSERT INTO users (username, password) "
        "VALUES (:username, :password_hash) "
        "RETURNING id"
    )
    try:
        result = db.session.execute(
            query, {"username": username, "password_hash": password_hash}
        )
        row = result.first()
        db.session.commit()
        if row:
            return {"id": row[0]}
    except IntegrityError:
        db.session.rollback()
        return None
    return None


def add_bookmark(user_id, article_id):
    """
    Links a user to an article as a bookmark.
    
    Args:
        user_id (int): The user's ID.
        article_id (int): The article's ID.
        
    Returns:
        bool: True if the bookmark was successfully added.
    """
    query = text('INSERT INTO bookmarks ("user", article) ' "VALUES (:user_id, :article_id)")
    db.session.execute(query, {"user_id": user_id, "article_id": article_id})
    db.session.commit()
    return True


def del_bookmark(user_id, article_id):
    """
    Removes a bookmark link between a user and an article.
    
    Args:
        user_id (int): The user's ID.
        article_id (int): The article's ID.
        
    Returns:
        bool: True if the bookmark was successfully removed.
    """
    query = text(
        "DELETE FROM bookmarks "
        'WHERE "user" = :user_id AND article = :article_id'
    )
    db.session.execute(query, {"user_id": user_id, "article_id": article_id})
    db.session.commit()
    return True


def get_bookmarks(user_id):
    """
    Retrieves all articles bookmarked by a specific user.
    
    Args:
        user_id (int): The user's ID.
        
    Returns:
        list: A list of dictionaries containing bookmarked article details.
    """
    query = text(
        'SELECT b.article, a.title, a.content, o.name, mo.outputs '
        'FROM bookmarks b '
        'JOIN articles a ON b.article = a.id '
        'JOIN news_outlets o ON a.news_outlet = o.id '
        'JOIN model_outputs mo ON a.id = mo.article '
        'WHERE b."user" = :user_id'
    )
    result = db.session.execute(query, {"user_id": user_id}).fetchall()
    res = []
    for row in result:
        res.append(
            {
                "id": row[0],
                "title": row[1],
                "content": row[2],
                "news_outlet": row[3],
                "score": row[4],
            }
        )
    return res


def check_bookmark(user_id, article_id):
    """
    Checks if a specific user has bookmarked a specific article.
    
    Args:
        user_id (int): The user's ID.
        article_id (int): The article's ID.
        
    Returns:
        bool: True if the bookmark exists, False otherwise.
    """
    query = text(
        'SELECT 1 FROM bookmarks '
        'WHERE "user" = :user_id AND article = :article_id'
    )
    result = db.session.execute(query, {"user_id": user_id, "article_id": article_id}).first()
    return result is not None
