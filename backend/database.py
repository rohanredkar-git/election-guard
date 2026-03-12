import sqlalchemy
import os

from sqlalchemy.engine import URL

def start():
    url_object = URL.create(
        "postgresql",
        username="username",
        password="password",
        host="localhost",
        port=5432,
        database="articledb"
    )
    print(url_object)
    engine = sqlalchemy.create_engine(url_object)
    inspector = sqlalchemy.inspect(engine)

    table_names = inspector.get_table_names()
    print(table_names)

    conn = engine.connect()
    inspector = sqlalchemy.inspect(engine)
    table_names = inspector.get_table_names()

    for table_name in table_names:
        print(table_name)

    metadata = sqlalchemy.MetaData()
    students = sqlalchemy.Table("testtable", metadata, autoload_with=engine)
    query = students.select()
    print(query)

    exe = conn.execute(query)
    result = exe.fetchmany(5)
    print(result)

    query = sqlalchemy.insert(students).values(name="Hello World", course="COMP9900", mark="80")
    conn.execute(query)

    result = conn.execute(students.select()).fetchall()
    print(result)

