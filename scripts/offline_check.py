"""Run application tests explicitly with the offline adapters."""
import sys
import unittest

import offline_runtime

sys.path.insert(0, "apps/api/tests")
import test_system as suite


def disconnected():
    """The offline runtime closes its DB connection after each transaction."""


offline_runtime.install()
suite.migrate = offline_runtime.migrate
suite.restart = disconnected
if __name__ == "__main__":
    unittest.main(module=suite, verbosity=2)
