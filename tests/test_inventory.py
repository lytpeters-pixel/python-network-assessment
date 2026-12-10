from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from network_assessment.__main__ import main
from network_assessment.inventory import compare, load_inventory

APPROVED = Path("lab/approved.json")
OBSERVED = Path("lab/observed.json")


class InventoryTests(unittest.TestCase):
    def parse(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            path.write_text(text, encoding="utf-8")
            return load_inventory(path)

    def test_comparison_and_empty_inventory(self):
        rows = compare(load_inventory(APPROVED), load_inventory(OBSERVED))
        self.assertEqual([row["status"] for row in rows],
                         ["matched", "missing", "unexpected", "label_changed"])
        self.assertEqual(compare({}, {}), [])

    def test_duplicate_endpoint_aliases(self):
        items = json.loads(OBSERVED.read_text())
        duplicate = items["services"][-1].copy()
        duplicate["address"] = "::1"
        items["services"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "duplicate endpoint"):
            self.parse(json.dumps(items))

    def test_invalid_fields(self):
        expected = {"address": "127.0.0.1", "transport": "tcp", "port": 8080, "name": "test"}
        for key, value in [("address", "8.8.8.8"), ("address", "::1%lo0"), ("port", True),
                           ("port", 65536), ("port", 0), ("transport", "sctp"), ("name", "")]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.parse(json.dumps({"scope": "local-lab", "services": [dict(expected, **{key: value})]}))

    def test_duplicate_json_field(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            self.parse('{"scope":"local-lab","scope":"local-lab","services":[]}')

    def test_cli_distinguishes_drift_from_error(self):
        flags = ["--approved", str(APPROVED), "--observed"]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(flags + [str(OBSERVED)]), 0)
            self.assertEqual(main(flags + [str(OBSERVED), "--fail-on-drift"]), 1)
            self.assertEqual(main(flags + [str(APPROVED), "--fail-on-drift"]), 0)
            with self.assertRaises(SystemExit) as caught:
                main(flags + ["lab/absent.json"])
        self.assertEqual(caught.exception.code, 2)
