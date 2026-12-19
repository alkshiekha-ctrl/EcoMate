import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from storage import initialize, add_user, add_suggestion


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'accounts.db'
        initialize(self.db)

    def read(self, sql):
        with closing(sqlite3.connect(self.db)) as conn:
            return conn.execute(sql).fetchall()

    def test_existing_user_schema_preserved(self):
        add_user(self.db, 'sample@example.com', 'test-hash')
        initialize(self.db)
        self.assertEqual(self.read('SELECT email,password FROM users'), [('sample@example.com', 'test-hash')])

    def test_duplicate_user_rejected(self):
        add_user(self.db, 'sample@example.com', 'test-hash')
        with self.assertRaises(sqlite3.IntegrityError):
            add_user(self.db, 'sample@example.com', 'second')
        self.assertEqual(len(self.read('SELECT * FROM users')), 1)

    def test_suggestion_persists(self):
        add_suggestion(self.db, 'Example item')
        initialize(self.db)
        self.assertEqual(self.read('SELECT name FROM item_suggestions'), [('Example item',)])

    def test_parameterized_sql(self):
        item = "x'); DROP TABLE users;--"
        add_suggestion(self.db, item)
        self.assertEqual(self.read('SELECT name FROM item_suggestions'), [(item,)])
        self.assertEqual(self.read('SELECT * FROM users'), [])

if __name__ == '__main__':
    unittest.main()
