import importlib.util
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

HAS_FLASK = importlib.util.find_spec('flask') is not None
if HAS_FLASK:
    from main import create_app, BASE
    from werkzeug.security import check_password_hash


@unittest.skipUnless(HAS_FLASK, 'Flask is not installed; install requirements.txt')
class FlaskTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'accounts.db'
        self.app = create_app(self.db)
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_root(self):
        response = self.client.get('/')
        if (BASE / 'Create Account.html').is_file():
            self.assertEqual(response.status_code, 200)
        else:
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.location, '/home')

    def test_home_and_assets(self):
        for url in ['/home', '/dashboard/css/styles.css', '/dashboard/js/app.js', '/search.html', '/bin_result.html?item=Cardboard', '/bin-search.js', '/add_food.html', '/food_tracker.html', '/script.js', '/style.css']:
            with self.subTest(url=url):
                with self.client.get(url) as response:
                    self.assertEqual(response.status_code, 200)
        with self.client.get('/home') as response:
            self.assertIn(b'EcoMate | Home', response.data)

    def test_private_files(self):
        for url in ['/accounts.db', '/main.py', '/storage.py', '/tests/test_flask.py', '/dashboard/index.html', '/dashboard/../main.py']:
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_signup(self):
        response = self.client.post('/signup', data={'email':'sample@example.com','password':'test-password'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/home')
        with closing(sqlite3.connect(self.db)) as conn:
            email, password = conn.execute('SELECT email,password FROM users').fetchone()
        self.assertEqual(email, 'sample@example.com')
        self.assertTrue(check_password_hash(password, 'test-password'))
        self.assertEqual(self.client.post('/signup', data={'email':email,'password':'other'}).status_code, 409)
        self.assertEqual(self.client.post('/signup', data={}).status_code, 400)

    def test_suggestion_success(self):
        response = self.client.post('/api/suggestions', json={'name':'  Sample item  '})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json, {'message':'Suggestion saved.'})
        with closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute('SELECT name FROM item_suggestions').fetchall(), [('Sample item',)])

    def test_invalid_suggestions(self):
        for value in ['', ' ', 'x'*101, 123, None, []]:
            self.assertEqual(self.client.post('/api/suggestions', json={'name':value}).status_code, 400)
        self.assertEqual(self.client.post('/api/suggestions', data='bad', content_type='application/json').status_code, 400)
        with closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute('SELECT * FROM item_suggestions').fetchall(), [])

if __name__ == '__main__':
    unittest.main()
