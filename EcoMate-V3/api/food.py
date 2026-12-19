from contextlib import closing
from datetime import date
from flask import Blueprint, jsonify, request
from auth import current_user_id
from db import get_connection
food_bp = Blueprint('food', __name__)
CATEGORIES = {'Fruit & Vegetables','Dairy','Meat & Fish','Bakery','Other'}

def validate(data):
    if not isinstance(data, dict): raise ValueError('Invalid food')
    name = data.get('name'); category = data.get('category'); quantity = data.get('quantity')
    if not isinstance(name,str) or not 1 <= len(name.strip()) <= 255: raise ValueError('Enter a food name')
    if category not in CATEGORIES: raise ValueError('Choose a category')
    if isinstance(quantity,bool) or not isinstance(quantity,int) or not 1 <= quantity <= 100000: raise ValueError('Invalid quantity')
    expiry = date.fromisoformat(data.get('expiryDate',''))
    kind = data.get('expiryType','use_by'); reminder = data.get('reminder',True)
    if kind not in ('use_by','best_before') or not isinstance(reminder,bool): raise ValueError('Invalid expiry settings')
    return name.strip(), category, quantity, expiry, kind, reminder

@food_bp.route('/api/foods', methods=['GET','POST'])
@food_bp.route('/api/foods/<int:item_id>', methods=['PUT','PATCH'])
def foods(item_id=None):
    uid = current_user_id()
    if uid is None: return jsonify(error='Please log in'),401
    with closing(get_connection()) as db, closing(db.cursor(dictionary=True)) as cur:
        if request.method == 'GET':
            cur.execute('SELECT item_id AS id,name,category,quantity,expiry_date,expiry_type,status,reminder FROM items WHERE user_id=%s ORDER BY expiry_date,item_id',(uid,))
            rows=cur.fetchall()
            for row in rows:
                row['expiryDate']=row.pop('expiry_date').isoformat(); row['expiryType']=row.pop('expiry_type'); row['reminder']=bool(row['reminder'])
            return jsonify(rows)
        if request.method == 'PATCH':
            data=request.get_json(silent=True)
            status=data.get('status') if isinstance(data,dict) else None
            if status not in ('eaten','wasted'): return jsonify(error='Invalid status'),400
            cur.execute("UPDATE items SET status=%s WHERE item_id=%s AND user_id=%s AND status='active'",(status,item_id,uid))
        else:
            try: values=validate(request.get_json(silent=True))
            except (ValueError,TypeError): return jsonify(error='Invalid food details'),400
            if request.method=='POST':
                cur.execute('INSERT INTO items (name,category,quantity,expiry_date,expiry_type,reminder,user_id) VALUES (%s,%s,%s,%s,%s,%s,%s)',(*values,uid))
                new_id=cur.lastrowid; db.commit(); return jsonify(id=new_id),201
            cur.execute("SELECT item_id FROM items WHERE item_id=%s AND user_id=%s AND status='active' FOR UPDATE",(item_id,uid))
            if not cur.fetchone(): return jsonify(error='Item unavailable'),404
            cur.execute('UPDATE items SET name=%s,category=%s,quantity=%s,expiry_date=%s,expiry_type=%s,reminder=%s WHERE item_id=%s AND user_id=%s',(*values,item_id,uid))
            db.commit(); return jsonify(message='Saved')
        if not cur.rowcount: return jsonify(error='Item unavailable'),404
        db.commit(); return jsonify(message='Saved')

@food_bp.get('/api/me')
def me():
    uid=current_user_id()
    if uid is None: return jsonify(error='Please log in'),401
    with closing(get_connection()) as db, closing(db.cursor(dictionary=True)) as cur:
        cur.execute('SELECT email,points FROM users WHERE user_id=%s',(uid,)); row=cur.fetchone()
        return jsonify(row) if row else (jsonify(error='Account unavailable'),401)

@food_bp.post('/api/suggestions')
def suggestion():
    uid=current_user_id()
    if uid is None: return jsonify(error='Please log in'),401
    data=request.get_json(silent=True); name=data.get('name') if isinstance(data,dict) else None
    if not isinstance(name,str) or not 1<=len(name.strip())<=100: return jsonify(error='Invalid item name'),400
    with closing(get_connection()) as db, closing(db.cursor()) as cur:
        cur.execute('INSERT INTO item_suggestions (user_id,name) VALUES (%s,%s)',(uid,name.strip())); db.commit()
    return jsonify(message='Suggestion saved'),201

@food_bp.post('/api/logout')
def logout():
    from auth import hash_token
    token=request.headers.get('Authorization','')
    if token.startswith('Bearer '):
        with closing(get_connection()) as db, closing(db.cursor()) as cur:
            cur.execute('DELETE FROM auth_tokens WHERE token_hash=%s',(hash_token(token[7:]),)); db.commit()
    return jsonify(message='Logged out')
