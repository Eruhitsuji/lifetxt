import unittest

from lifetxt.login_limiter import BrowserLoginLimiter
from lifetxt.remote_access import RemoteAccessError


class BrowserLoginLimiterTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.limiter = BrowserLoginLimiter(clock=lambda: self.now, total_limit=3, window=60)

    def test_peer_and_global_limits_and_expiry(self):
        self.limiter.check("a", 2)
        self.limiter.check("a", 2)
        with self.assertRaises(RemoteAccessError) as error:
            self.limiter.check("a", 2)
        self.assertEqual(error.exception.status, 429)
        self.limiter.check("b", 2)
        with self.assertRaises(RemoteAccessError):
            self.limiter.check("c", 2)
        self.assertNotIn("c", self.limiter._counts)
        self.now = 60
        self.limiter.check("c", 2)
        self.assertEqual(dict(self.limiter._counts), {"c": 1})

    def test_rejected_peers_do_not_grow_state(self):
        for i in range(3):
            self.limiter.check(str(i))
        for i in range(1000):
            with self.assertRaises(RemoteAccessError):
                self.limiter.check("other-" + str(i))
        self.assertEqual(len(self.limiter._events), 3)
        self.assertEqual(len(self.limiter._counts), 3)
