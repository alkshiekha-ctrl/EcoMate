from contextlib import closing
from flask import jsonify, request, Blueprint
from werkzeug.security import check_password_hash
from db import get_connection
from auth import create_token
login_bp = Blueprint('login', __name__)
@login_bp.post('/login')
def login():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): return jsonify(error='Invalid request'),400
    email=data.get('email'); password=data.get('password')
    if not isinstance(email,str) or not isinstance(password,str) or len(email)>255 or len(password)>1024: return jsonify(error='Invalid credentials'),400
    with closing(get_connection()) as db, closing(db.cursor(dictionary=True)) as cur:
        cur.execute('SELECT user_id,password_hash FROM users WHERE email=%s',(email.strip().lower(),)); row=cur.fetchone()
    if not row or not check_password_hash(row['password_hash'],password): return jsonify(error='Wrong email or password'),401
    return jsonify(message='Logged in',token=create_token(row['user_id']))
