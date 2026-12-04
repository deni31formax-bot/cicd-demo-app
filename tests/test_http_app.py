import unittest

from src.http_app import get_response


class TestHttpApp(unittest.TestCase):
    def test_health(self):
        self.assertEqual(get_response('/health'), (200, {'status': 'ok'}))

    def test_add(self):
        self.assertEqual(get_response('/add?a=2&b=3'), (200, {'result': 5}))

    def test_invalid_operands(self):
        for path in ('/add?a=x&b=3', '/add?a=2', '/add?a=2&a=1&b=3'):
            with self.subTest(path=path):
                self.assertEqual(get_response(path)[0], 400)

    def test_unknown_path(self):
        self.assertEqual(get_response('/unknown')[0], 404)
