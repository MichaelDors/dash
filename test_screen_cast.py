import io
import json
import unittest

from screen_cast import ScreenCast, CastError
from dash_app import DashRequestHandler


class CastTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.cast = ScreenCast(lambda: self.now)
        self.sender = self.cast.action({'action': 'start'})
        self.receiver = dict(session=self.sender['session'], **self.cast.action({
            'action': 'join', 'session': self.sender['session']}))

    def call(self, client, action, **extra):
        return self.cast.action(dict(client, action=action, **extra))

    def test_offer_answer_and_stop(self):
        self.call(self.sender, 'offer', receiver=self.receiver['token'], description={'type': 'offer', 'sdp': 'offer'})
        self.assertEqual(self.call(self.receiver, 'poll')['offer']['sdp'], 'offer')
        self.call(self.receiver, 'answer', description={'type': 'answer', 'sdp': 'answer'})
        self.assertEqual(self.call(self.sender, 'poll')['answer']['sdp'], 'answer')
        self.call(self.sender, 'stop')
        self.assertIsNone(self.cast.status()['session'])
        with self.assertRaises(CastError):
            self.call(self.receiver, 'poll')

    def test_exclusive_claims(self):
        for body in ({'action': 'start'}, {'action': 'join', 'session': self.sender['session']}):
            with self.assertRaises(CastError) as caught:
                self.cast.action(body)
            self.assertEqual(caught.exception.status, 409)

    def test_tokens_and_roles(self):
        with self.assertRaises(CastError):
            self.call(dict(self.sender, token='wrong'), 'stop')
        with self.assertRaises(CastError):
            self.call(self.receiver, 'offer', description={'type': 'offer', 'sdp': 'no'})
        self.assertIsNotNone(self.cast.status()['session'])
        self.assertEqual(set(self.cast.status()), {'session'})

    def test_sender_expiry(self):
        self.now = 31
        self.assertIsNone(self.cast.status()['session'])
        self.cast.action({'action': 'start'})

    def test_receiver_expiry_and_rejoin(self):
        self.call(self.sender, 'offer', receiver=self.receiver['token'], description={'type': 'offer', 'sdp': 'old'})
        self.now = 21
        self.assertIsNone(self.call(self.sender, 'poll')['receiver'])
        replacement = self.cast.action({'action': 'join', 'session': self.sender['session']})
        self.assertNotEqual(replacement['token'], self.receiver['token'])
        with self.assertRaises(CastError):
            self.call(self.sender, 'offer', receiver=self.receiver['token'], description={'type': 'offer', 'sdp': 'stale'})
        self.assertIsNone(self.call(dict(self.receiver, **replacement), 'poll')['offer'])

    def test_receiver_disconnect_preserves_sender(self):
        self.call(self.receiver, 'stop')
        self.assertEqual(self.cast.status()['session'], self.sender['session'])
        self.assertIsNone(self.call(self.sender, 'poll')['receiver'])

    def test_invalid_description(self):
        for description in (None, [], {'type': 'answer', 'sdp': 'x'}, {'type': 'offer', 'sdp': 'x' * 100001}):
            with self.assertRaises(CastError):
                self.call(self.sender, 'offer', receiver=self.receiver['token'], description=description)


class RouteTests(unittest.TestCase):
    def request(self, body, origin='http://localhost:8080'):
        handler = DashRequestHandler.__new__(DashRequestHandler)
        handler.screen_cast = ScreenCast()
        handler.path = '/api/cast'
        handler.headers = {'Host': 'localhost:8080', 'Origin': origin, 'Content-Length': str(len(body))}
        handler.rfile = io.BytesIO(body)
        result = []
        handler._send_json = lambda data, status=200: result.append((status, data))
        handler.do_POST()
        return result[0]

    def test_route_start(self):
        code, body = self.request(b'{"action":"start"}')
        self.assertEqual(code, 200)
        self.assertTrue(body['token'])

    def test_cross_origin_rejected(self):
        self.assertEqual(self.request(b'{"action":"start"}', 'http://other')[0], 403)

    def test_invalid_requests(self):
        for body in (b'not json', b'[]', b'null', b'', b'x' * 131073):
            self.assertEqual(self.request(body)[0], 400)


if __name__ == '__main__':
    unittest.main()
