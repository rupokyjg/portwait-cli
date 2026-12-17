import unittest

from portwait.waiter import TargetError, parse_target


class TargetEdgeCaseTest(unittest.TestCase):
    def test_empty_target(self):
        with self.assertRaises(TargetError):
            parse_target("   ")

    def test_non_numeric_port(self):
        with self.assertRaises(TargetError):
            parse_target("db.local:postgres")

    def test_unclosed_bracket(self):
        with self.assertRaises(TargetError):
            parse_target("[::1:443")

    def test_bracket_without_port(self):
        with self.assertRaises(TargetError):
            parse_target("[::1]")
