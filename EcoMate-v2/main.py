from pathlib import Path
import sqlite3

from flask import Flask, request, redirect, send_from_directory, abort, jsonify
from werkzeug.security import generate_password_hash

from storage import initialize, add_user, add_suggestion

BASE = Path(__file__).resolve().parent


def create_app(database=None):
    app = Flask(__name__, static_folder=None)
    app.config['DATABASE'] = str(database if database is not None else BASE / 'accounts.db')
    initialize(app.config['DATABASE'])

    @app.route('/')
    def index():
        # The registration HTML was not included in the supplied files.
        if (BASE / 'Create Account.html').is_file():
            return send_from_directory(BASE, 'Create Account.html')
        return redirect('/home')

    @app.route('/signup', methods=['POST'])
    def signup():
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not email or '@' not in email or not password.strip():
            return 'A valid email and password are required', 400
        try:
            add_user(app.config['DATABASE'], email, generate_password_hash(password))
        except sqlite3.IntegrityError:
            return 'Email already in use', 409
        return redirect('/home')

    @app.route('/home')
    def home():
        return send_from_directory(BASE / 'dashboard', 'index.html')

    @app.route('/api/suggestions', methods=['POST'])
    def suggestions():
        data = request.get_json(silent=True)
        name = data.get('name') if isinstance(data, dict) else None
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
            return jsonify(error='Enter an item name of 1 to 100 characters.'), 400
        try:
            add_suggestion(app.config['DATABASE'], name.strip())
        except sqlite3.Error:
            app.logger.exception('Could not save item suggestion')
            return jsonify(error='Unable to save suggestion. Please try again.'), 500
        return jsonify(message='Suggestion saved.'), 201

    @app.route('/search.html')
    def search():
        return send_from_directory(BASE, 'search.html')

    @app.route('/bin_result.html')
    def bin_result():
        return send_from_directory(BASE, 'bin_result.html')

    @app.route('/dashboard/<path:filename>')
    def dashboard_assets(filename):
        if filename not in ('css/styles.css', 'js/app.js'):
            abort(404)
        return send_from_directory(BASE / 'dashboard', filename)

    @app.route('/<path:filename>')
    def site_files(filename):
        # Preserve the original root-level HTML/assets convention, but do not
        # expose source directories, tests, database or documentation.
        if '/' in filename or '\\' in filename or filename.startswith('.'):
            abort(404)
        if Path(filename).suffix.lower() not in ('.html', '.css', '.js', '.png', '.jpg', '.svg'):
            abort(404)
        return send_from_directory(BASE, filename)

    return app


if __name__ == '__main__':
    create_app().run()
