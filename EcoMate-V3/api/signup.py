from contextlib import closing
from flask import Blueprint,jsonify,request
from werkzeug.security import generate_password_hash
from mysql.connector import IntegrityError
from db import get_connection
from auth import create_token
signup_bp=Blueprint('signup',__name__)
@signup_bp.post('/signup')
def signup():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): return jsonify(error='Invalid request'),400
    email=data.get('email'); password=data.get('password')
    if not isinstance(email,str) or not isinstance(password,str): return jsonify(error='Invalid credentials'),400
    email=email.strip().lower()
    if '@' not in email or len(email)>255 or not 8<=len(password)<=1024: return jsonify(error='Invalid email or password'),400
    try:
        with closing(get_connection()) as db, closing(db.cursor()) as cur:
            cur.execute('INSERT INTO users (email,password_hash) VALUES (%s,%s)',(email,generate_password_hash(password))); uid=cur.lastrowid; db.commit()
    except IntegrityError as e:
        if e.errno==1062: return jsonify(error='Email already in use'),409
        raise
    return jsonify(message='Account created',token=create_token(uid)),201
