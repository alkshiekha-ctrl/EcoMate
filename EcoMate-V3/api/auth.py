import hashlib
import secrets
from datetime import datetime, timedelta
from flask import request
from db import get_connection


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_token(user_id):
    token = secrets.token_hex(32)
    mydb = get_connection()
    cursor = mydb.cursor()
    cursor.execute("INSERT INTO auth_tokens (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
                   (hash_token(token), user_id, datetime.now() + timedelta(days=7)))
    mydb.commit()
    mydb.close()
    return token


def current_user_id():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None

    mydb = get_connection()
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT user_id FROM auth_tokens WHERE token_hash = %s AND expires_at > %s",
                   (hash_token(header[7:]), datetime.now()))
    row = cursor.fetchone()
    mydb.close()

    if row is None:
        return None
    return row["user_id"]
