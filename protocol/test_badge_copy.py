import os
import unittest

ROOT = os.path.dirname(os.path.dirname(__file__))
SHARED = os.path.join(ROOT, "protocol", "circle_protocol.py")
BADGE = os.path.join(ROOT, "badge", "apps", "circle", "circle_protocol.py")


class BadgeCopyTests(unittest.TestCase):
    def test_badge_protocol_matches_shared_protocol(self):
        with open(SHARED, "r", encoding="utf-8") as handle:
            shared = handle.read()
        with open(BADGE, "r", encoding="utf-8") as handle:
            badge = handle.read()
        self.assertEqual(shared, badge)


if __name__ == "__main__":
    unittest.main()
