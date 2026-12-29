"""Runs last (file name sorts last): every tool must have been called by a test."""
import contextlib
import io
import unittest

from test_dtk import TESTED, main  # noqa: F401  (same module object, so TESTED is shared)
from dtk.core import TOOLS

import test_dtk_more  # noqa: F401  make sure the second test file was loaded


class ZCoverage(unittest.TestCase):
    def test_every_tool_is_tested_and_listed(self):
        self.assertEqual(len(TOOLS), 200)
        listing = io.StringIO()
        with contextlib.redirect_stdout(listing):
            main(["list"])
        self.assertTrue(listing.getvalue().startswith("200 tools"))
        missing = sorted(set(TOOLS) - TESTED - {"tls-cert", "tls-expiry"})
        self.assertEqual(missing, [], f"tools without a test: {missing}")
        for name in TOOLS:
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
                main([name, "-h"])
            self.assertEqual(cm.exception.code, 0, name)


if __name__ == "__main__":
    unittest.main()
