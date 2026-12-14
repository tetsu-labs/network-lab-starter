import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cisco_checks import import_interface_status


class CiscoTests(unittest.TestCase):
    def test_fixed_columns_preserve_empty_and_spaced_names(self):
        def line(port, name, status, vlan):
            return f"{port:<12}{name:<19}{status:<13}{vlan:<11}{'full':<8}{'1000':<7}copper"

        with TemporaryDirectory() as directory:
            path = Path(directory) / "switch.txt"
            path.write_text("switch#show interfaces status\n"
                            "Port        Name               Status       Vlan       Duplex Speed  Type\n"
                            + line("Gi1/0/1", "building A loop", "err-disabled", "1") + "\n"
                            + line("Gi1/0/2", "", "connected", "trunk") + "\nswitch#\n",
                            encoding="utf-8")
            result = import_interface_status(path)
            self.assertEqual(result["status"], "OK")
            self.assertEqual([row["assessment"] for row in result["interfaces"]],
                             ["ERR_DISABLED", "UP"])
            self.assertEqual(result["interfaces"][1]["vlan"], "trunk")
            path.write_text("% Invalid input\n", encoding="utf-8")
            self.assertEqual(import_interface_status(path)["status"], "UNKNOWN")
