from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory
from mysql.connector import Error
load_dotenv()
from login import login_bp
from products import products_bp
from signup import signup_bp
from teams import teams_bp
from recipes import recipes_bp
from food import food_bp

PUBLIC = Path(__file__).resolve().parent.parent / 'public'
app = Flask(__name__, static_folder=str(PUBLIC), static_url_path='')
app.config['MAX_CONTENT_LENGTH'] = 128 * 1024
for bp in (login_bp, products_bp, signup_bp, teams_bp, recipes_bp, food_bp):
    app.register_blueprint(bp)
@app.get('/')
def index():
    return send_from_directory(PUBLIC, 'index.html')
@app.get('/health')
def health():
    return jsonify(status='ok')
@app.errorhandler(Error)
def database_error(error):
    app.logger.exception('Database operation failed')
    return jsonify(error='Database unavailable or operation failed'), 503
@app.after_request
def headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'same-origin'
    if response.is_json:
        response.headers['Cache-Control'] = 'no-store'
    return response
if __name__ == '__main__':
    app.run()
