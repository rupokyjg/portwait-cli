import unittest

from portwait.cli import EXIT_TIMEOUT, EXIT_USAGE, build_parser, main


class ParserTest(unittest.TestCase):
    def test_defaults(self):
        args = build_parser().parse_args(["db.local:5432"])
        self.assertEqual(args.timeout, 30.0)
        self.assertEqual(args.interval, 0.5)
        self.assertEqual(args.max_interval, 5.0)
        self.assertFalse(args.as_json)

    def test_overrides(self):
        args = build_parser().parse_args(
            ["db.local:5432", "--timeout", "2", "--interval", "0.1", "--json"]
        )
        self.assertEqual(args.timeout, 2.0)
        self.assertEqual(args.interval, 0.1)
        self.assertTrue(args.as_json)


class MainTest(unittest.TestCase):
    def test_bad_target_returns_usage(self):
        self.assertEqual(main(["db.local"]), EXIT_USAGE)

    def test_closed_port_returns_timeout(self):
        code = main(["127.0.0.1:1", "--timeout", "0.3", "--interval", "0.1"])
        self.assertEqual(code, EXIT_TIMEOUT)
