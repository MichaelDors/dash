import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

from dash_app import SpotifyApp, SpotifyClient


def response(data=None):
    stream = io.BytesIO(json.dumps(data).encode())
    stream.status = 204 if data is None else 200
    return stream


def error(code, reason=None, delay=20):
    return HTTPError("mock", code, "private", {"Retry-After": str(delay)},
                     io.BytesIO(json.dumps({"error": reason}).encode()))


class SpotifyAuthTests(unittest.TestCase):
    uri = "https://example.org/custom/callback/"
    token = {"access_token": "access", "expires_in": 3600}

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "tokens.json"
        self.client = SpotifyClient(self.path)
        self.client.save_config("first", "private", "original", self.uri)
        mock = patch("dash_app.urlopen")
        self.http = mock.start()
        self.addCleanup(mock.stop)

    def begin(self):
        url = self.client.begin_auth("second", "replacement", self.uri, True)
        query = parse_qs(urlparse(url).query)
        self.assertEqual(query["redirect_uri"], [self.uri])
        self.assertNotIn("replacement", url)
        return query["state"][0]

    def test_exchange_and_cancel(self):
        c = self.client
        self.assertFalse(c.is_authenticated())
        state = self.begin()
        self.assertEqual(c.exchange_code("wrong", "code", False)[1], "expired")
        self.assertEqual(c.exchange_code(state, "", True)[1], "cancelled")
        self.http.side_effect = [error(401, "invalid_client"), error(400, "invalid_grant"),
                                 response(self.token), response(dict(self.token, refresh_token="rotated"))]
        for expected in ["invalid_client", "expired", "temporary"]:
            self.assertEqual(c.exchange_code(self.begin(), "code", False)[1], expected)
            self.assertEqual(SpotifyClient(self.path).refresh_token, "original")
        state = self.begin()
        self.assertEqual(c.exchange_code(state, "code", False), ("/wide.html", "success"))
        self.assertEqual(parse_qs(self.http.call_args.args[0].data.decode())["redirect_uri"], [self.uri])
        self.assertTrue(c.is_authenticated())
        self.assertEqual(SpotifyClient(self.path).refresh_token, "rotated")
        self.assertEqual(c.exchange_code(state, "code", False)[1], "expired")
        for value in ["rotated", "replacement", "second", "access"]:
            self.assertNotIn(value, json.dumps(c.status()))
        c.save_config("third", "private")
        self.assertIsNone(c.refresh_token)

    def test_rejected_refresh_stops_across_restart(self):
        for reason, state in [("invalid_grant", "reauthorize"), ("invalid_client", "invalid_client")]:
            self.client.save_config("first", "private", "original")
            self.http.reset_mock()
            self.http.side_effect = error(400, reason)
            self.client.get_currently_playing()
            for c in [self.client, SpotifyClient(self.path)]:
                self.assertFalse(c.is_authenticated())
                self.assertEqual(c.status()["state"], state)
                self.assertIsNone(c.get_currently_playing())
            self.http.assert_called_once()

    def test_401_rotation_and_expiry(self):
        c = self.client
        self.http.side_effect = [response(self.token), error(401),
                                 response(dict(self.token, refresh_token="rotated")), response(),
                                 response(self.token), error(401), response(self.token), error(401)]
        self.assertEqual(c.get_currently_playing(), {})
        self.assertTrue(c.is_authenticated())
        self.assertEqual(SpotifyClient(self.path).refresh_token, "rotated")
        c.expires_at = 0
        self.assertIsNone(c.get_currently_playing())
        self.assertEqual(c.status()["state"], "unauthorized")
        self.assertEqual(self.http.call_count, 8)
        self.assertEqual(c.refresh_token, "rotated")

    @patch("threading.Thread.start", lambda thread: thread.run())
    def test_backoff_preserves_playback_until_idle(self):
        for failure, state in [(URLError("private"), "network"), (error(503), "temporary"),
                               (error(429), "rate_limit"),
                               (error(429, {"reason": "QUOTA_EXCEEDED"}), "quota")]:
            c = SpotifyClient(self.path)
            app = SpotifyApp(c)
            self.http.reset_mock()
            self.http.side_effect = [response(self.token), response({
                "item": {"name": "Track", "duration_ms": 30000, "artists": [{"name": "Artist"}],
                         "album": {"images": [{"url": "cover"}]}},
                "progress_ms": 1000, "is_playing": True}), failure, response()]
            app._fetch_now()
            self.assertTrue(app.consume_playback_started_event())
            app._fetch_now()
            self.assertEqual(app.to_payload()["connection_state"], state)
            self.assertTrue(c.is_authenticated())
            self.assertEqual((app.track_name, app.artist_name, app.album_art_url, app.progress_ms),
                             ("Track", "Artist", "cover", 1000))
            self.assertFalse(app.consume_playback_stopped_event())
            if state in ("rate_limit", "quota"):
                self.assertGreaterEqual(c.status()["retry_after"], 20)
            c.play()
            self.assertEqual(self.http.call_count, 3)
            c.retry_at = 0
            app._fetch_now()
            self.assertTrue(app.consume_playback_stopped_event())
            self.assertEqual(app.to_payload()["connection_state"], "idle")
