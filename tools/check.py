"""Run the suite and persist the result consumed by the CLI footer."""
import json
import sys
import unittest
from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    suite = unittest.defaultTestLoader.discover(str(root / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    path = root / "tools/build-status.json"
    status = json.loads(path.read_text())
    status["tests"] = f"{result.testsRun} passed" if result.wasSuccessful() else "failed"
    path.write_text(json.dumps(status) + "\n")
    sys.exit(0 if result.wasSuccessful() else 1)

