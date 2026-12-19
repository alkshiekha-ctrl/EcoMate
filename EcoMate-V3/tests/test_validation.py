import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'api'))
from food import validate
from app import app
class Validation(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate(dict(name=' Milk ',category='Dairy',quantity=1,expiryDate='2027-01-01'))[0],'Milk')
    def test_bad_quantity(self):
        with self.assertRaises(ValueError): validate(dict(name='Milk',category='Dairy',quantity=True,expiryDate='2027-01-01'))
    def test_routes(self):
        client=app.test_client()
        self.assertEqual(client.get('/health').status_code,200)
        self.assertEqual(client.get('/api/foods').status_code,401)
        self.assertEqual(client.get('/team').status_code,401)
        self.assertEqual(client.post('/recipes',json={}).status_code,401)
        self.assertEqual(client.post('/signup',json=[]).status_code,400)
        self.assertEqual(client.get('/index.html').status_code,200)
        self.assertEqual(client.get('/products/abc').status_code,400)
