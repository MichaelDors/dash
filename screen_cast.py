"""Ephemeral, single-display WebRTC signaling for a trusted local network."""
import secrets
import threading
import time


class CastError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class ScreenCast:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.session = None

    def _expire(self):
        s = self.session
        if s and self.clock() - s['sender_seen'] > 30:
            self.session = None
        elif s and s['receiver'] and self.clock() - s['receiver_seen'] > 20:
            s.update(receiver=None, offer=None, answer=None)

    def status(self):
        with self.lock:
            self._expire()
            return {'session': self.session['id'] if self.session else None}

    def action(self, body):
        with self.lock:
            self._expire()
            action = body.get('action')
            s = self.session
            if action == 'start':
                if s:
                    raise CastError('Another screen share is already active.', 409)
                self.session = dict(id=secrets.token_urlsafe(18), sender=secrets.token_urlsafe(24),
                                    sender_seen=self.clock(), receiver=None, receiver_seen=0,
                                    offer=None, answer=None)
                return {'session': self.session['id'], 'token': self.session['sender']}
            if not s or body.get('session') != s['id']:
                raise CastError('Screen sharing has ended.', 410)
            if action == 'join':
                if s['receiver']:
                    raise CastError('Another display is receiving this share.', 409)
                s.update(receiver=secrets.token_urlsafe(24), receiver_seen=self.clock(), offer=None, answer=None)
                return {'token': s['receiver']}
            token = body.get('token')
            role = 'sender' if token == s['sender'] else 'receiver' if token and token == s['receiver'] else None
            if not role:
                raise CastError('Invalid screen-sharing session.', 403)
            s[role + '_seen'] = self.clock()
            if action == 'poll':
                return ({'receiver': s['receiver'], 'answer': s['answer']} if role == 'sender'
                        else {'offer': s['offer']})
            if action == 'stop':
                if role == 'sender':
                    self.session = None
                else:
                    s.update(receiver=None, offer=None, answer=None)
                return {'ok': True}
            if action in ('offer', 'answer'):
                if role != ('sender' if action == 'offer' else 'receiver'):
                    raise CastError('Invalid signaling role.', 403)
                if action == 'offer' and body.get('receiver') != s['receiver']:
                    raise CastError('Display connection changed.', 409)
                description = body.get('description')
                if (not isinstance(description, dict) or description.get('type') != action
                        or not isinstance(description.get('sdp'), str)
                        or not 0 < len(description['sdp']) <= 100000):
                    raise CastError('Invalid session description.')
                s[action] = {'type': action, 'sdp': description['sdp']}
                return {'ok': True}
            raise CastError('Unknown screen-sharing action.')
