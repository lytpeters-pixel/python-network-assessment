from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from network_assessment.inventory import compare, load_inventory
from network_assessment.report import markdown


class InventoryPriorityTests(unittest.TestCase):
    def test_priority_distinguishes_declared_drift_from_network_observation(self):
        report = compare(load_inventory(Path("lab/policy-approved.json")),
                         load_inventory(Path("lab/policy-observed.json")))
        self.assertEqual([(row["status"], row["priority"]) for row in report],
                         [("configuration_changed", "high"), ("unexpected", "high"), ("missing", "low")])
        self.assertEqual(report[0]["configuration_drift"], ["exposure"])
        self.assertIn("Confirm service identity and actual reachability", markdown(report))

    def test_declared_loopback_must_match_bind_address(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "inventory.json"
            file.write_text('{"scope":"local-lab","services":[{"address":"127.0.0.1","transport":"tcp",'
                            '"port":8080,"name":"local","exposure":"shared-lab"}]}')
            with self.assertRaisesRegex(ValueError, "loopback"):
                load_inventory(file)
