"""SQLite persistence for the supplied signup and item suggestion features."""
import sqlite3
from contextlib import closing


def initialize(database):
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS users (email TEXT UNIQUE, password TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS item_suggestions (name TEXT NOT NULL)')


def add_user(database, email, password_hash):
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute('INSERT INTO users (email, password) VALUES (?, ?)', (email, password_hash))


def add_suggestion(database, name):
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute('INSERT INTO item_suggestions (name) VALUES (?)', (name,))
