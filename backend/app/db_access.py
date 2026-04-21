from app.db import global_engine, db
from app.models import Article, NewsOutlet, ModelOutput
from app.error import ArticleNotFound, UsernameAlreadyTaken, InvalidLoginCredentials
from sqlalchemy import text, select
from sqlalchemy.exc import IntegrityError


def get_all_articles():
    """
    TODO: remove for handover
    This is just an example function which gets a list of all articles
    in the database as if in the search format
    ---
    returns:
        - list:
            - items:
                - schema: (
                    article id (integer): identifier of the article,
                    article title (string): the title of the article,
                    article topic (string): the topic of the article,
                    outlet name (string): the outlet from which the article was sourced from
                )
    """
    with global_engine.connect() as conn:
        query = text(
            "SELECT a.id, a.title, a.topic, o.name "
            "FROM articles a "
            "JOIN news_outlets o "
            "ON a.news_outlet = o.id"
        )
        exe = conn.execute(query)
        result = exe.fetchall()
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
    """
    Retrieve details of a single article from the database
    ---
    parameters:
        - article_id (integer): unique identifier of the article attempted to be retrieved
    exceptions:
        - ArticleNotFound: there is no article matching article_id in the database
    returns:
        - dictionary: {
            id (integer): unique identifier of the article,
            title (string): title of the article,
            content (string): article body of the article,
            url (string): url where the orginal is hosted
            score (json string): llm model outputs
            nProvider (string): the news outlet from which the article is sourced from
        }

    """
    stmt = (
        select(Article, ModelOutput, NewsOutlet)
        .join(ModelOutput, Article.id == ModelOutput.article)
        .join(NewsOutlet, Article.news_outlet == NewsOutlet.id)
        .where(Article.id == article_id)
    )
    row = db.session.execute(stmt).first()
    if row is None:
        raise ArticleNotFound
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
    TODO: Remove this function for handover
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
    Get user details of account matching username from the database
    ---
    parameters:
        - username (string): a unique identifier for a user
    returns:
        - user details (dictionary): python dictionary containing user id and stored password hash
        - None: returned when database cannot find account matching username or returns more than one
        account for some reason (username should be enforced as unique in database)
    """
    with global_engine.connect() as conn:
        query = text(
            "SELECT u.id, u.password " "FROM users u " "WHERE u.username = :username"
        )
        exe = conn.execute(query, {"username": username})
        result = None
        try:
            result = exe.one()
        except:
            raise InvalidLoginCredentials()
        result = {"id": result[0], "password_hash": result[1]}
        return result
    return None


def get_users():
    """
    TODO: Remove this function for handover
    """
    with global_engine.connect() as conn:
        query = text("select * from users")
        exe = conn.execute(query)
        result = exe.fetchall()
    return result


def add_user(username, password_hash):
    """
    Add a new user account to the database
    ---
    parameters:
        - username (string): a unique identifier for the user
        - password (string): a bcrypt hashed password
    exceptions:
        - UsernameAlreadyTaken: An account with the same username exists in the database
        already
    returns:
        - user details (dictionary): a python dictionary containing the new user id
    """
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
            raise UsernameAlreadyTaken()

        conn.commit()
        result = exe.one()
        result = {"id": result[0]}
        return result
    return None


def add_bookmark(user_id, article_id):
    """
    Add a new bookmark associated with a user account for an article
    if one does not already exist
    ---
    parameters:
        - user_id (integer): a unique identifier for a user account
        - article_id (integer): unique identifier for an article
    returns:
        - success (boolean): a change has occurred
    """
    with global_engine.connect() as conn:
        query = text("INSERT INTO bookmarks " "VALUES (:user_id, :article_id)")
        try:
            conn.execute(query, {"user_id": user_id, "article_id": article_id})
        except IntegrityError:
            raise ArticleNotFound()
        conn.commit()
        return True
    return False


def del_bookmark(user_id, article_id):
    """
    Remove a bookmark associated with a user account for an article if it
    exists
    ---
    parameters:
        - user_id (integer): a unique identifier for a user account
        - article_id (integer): unique identifier for an article
    returns:
        - ok (boolean): no errors have occurred
    """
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
    """
    Retrieve information of all bookmarks belonging to a user account
    ---
    parameters:
        - user_id (integer): a unique identifier for a user account
    returns:
        - list:
            - items:
                - schema: (
                    id (integer): identifier of the article,
                    title (string): the title of the article,
                    content (string): the body of the article,
                    outlet name (string): the outlet from which the article was sourced from,
                    score (json string): the model outputs for the article
                )
    """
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
    """
    Check if there is a bookmark associated with a user account for an article
    ---
    parameters:
        - user_id (integer): a unique identifier for a user account
        - article_id (integer): unique identifier for an article
    returns:
        - success (boolean): a bookmark exists
    """
    with global_engine.connect() as conn:
        query = text(
            "SELECT 1 FROM bookmarks "
            'WHERE "user" = :user_id AND article = :article_id'
        )
        exe = conn.execute(query, {"user_id": user_id, "article_id": article_id})
        return exe.first() is not None
