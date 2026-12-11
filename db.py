import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from flask import g

load_dotenv(Path(__file__).with_name(".env"))


def connection():
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=os.environ["DB_HOST"], port=int(os.getenv("DB_PORT", "3306")),
            database=os.environ["DB_NAME"], user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], charset="utf8mb4",
        )
    return g.db


def rows(statement, params=()):
    with connection().cursor(dictionary=True) as cursor:
        cursor.execute(statement, params)
        return cursor.fetchall()


def execute(statement, params=()):
    with connection().cursor() as cursor:
        cursor.execute(statement, params)
        # Drain the final result packet returned by CALL.
        while cursor.nextset():
            pass


def close_db(error=None):
    if "db" in g:
        g.pop("db").close()
