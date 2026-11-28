import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

from src.app import IPApplication
from src.ip_address_info import IPAddressInfo
from src.ip_api_client import IPApiError


SUBNET_INPUTS = ["192.168.1.10/24"]

LOCATION = {
    "ip": "203.0.113.25", "country": "Tunisia", "region": "Tunis",
    "city": "Tunis", "latitude": 36.8, "longitude": 10.18,
    "isp": "Example ISP",
}
NETWORKS = [{
    "interface": "Wi-Fi", "ipv4": "192.168.1.10",
    "subnet_mask": "255.255.255.0", "mac": "AA:BB:CC:DD:EE:FF",
}]
PORTS = [(80, "http"), (443, "https")]


class AppIntegrationTests(unittest.TestCase):
    def run_app(self, inputs, api=None, net=None, scanner=None):
        """Run the application with scripted input and return its output."""
        api = api or MagicMock()
        net = net or MagicMock()
        scanner = scanner or MagicMock()
        queue = list(inputs) + ["0"]

        def fake_input(prompt=""):
            return queue.pop(0) if queue else "0"

        out = io.StringIO()
        with patch("src.app.IPApiClient", return_value=api), \
             patch("src.app.NetworkInfo", return_value=net), \
             patch("src.app.PortScanner", return_value=scanner), \
             patch("builtins.input", side_effect=fake_input), \
             redirect_stdout(out):
            IPApplication().run()
        return out.getvalue()

    def test_exit_immediately(self):
        output = self.run_app(["0"])
        self.assertIn("NETIP-INSPECTOR", output)
        self.assertIn("Goodbye!", output)

    def test_public_ipv4(self):
        api = MagicMock()
        api.get_ipv4.return_value = IPAddressInfo("203.0.113.25")
        output = self.run_app(["1"], api=api)
        self.assertIn("203.0.113.25", output)

    def test_public_ipv6_failure_is_reported(self):
        api = MagicMock()
        api.get_ipv6.side_effect = IPApiError("Unable to retrieve IPv6")
        output = self.run_app(["2"], api=api)
        self.assertIn("Unable to retrieve IPv6", output)
        self.assertIn("NETIP-INSPECTOR", output)

    def test_geolocation(self):
        api = MagicMock()
        api.get_location.return_value = LOCATION
        output = self.run_app(["4"], api=api)
        for text in ("Tunisia", "Tunis", "Example ISP"):
            self.assertIn(text, output)

    def test_local_network(self):
        net = MagicMock()
        net.get_network_details.return_value = NETWORKS
        output = self.run_app(["5"], net=net)
        self.assertIn("192.168.1.10", output)
        self.assertIn("AA:BB:CC:DD:EE:FF", output)

    def test_subnet_calculator(self):
        output = self.run_app(["6"] + SUBNET_INPUTS)
        for text in ("192.168.1.0", "192.168.1.255",
                     "0.0.0.255", "255.255.255.0", "254"):
            self.assertIn(text, output)

    def test_port_scan(self):
        scanner = MagicMock()
        scanner.scan.return_value = PORTS
        output = self.run_app(["7"], scanner=scanner)
        self.assertIn("80", output)
        self.assertIn("https", output)

    def test_full_report(self):
        api, net, scanner = MagicMock(), MagicMock(), MagicMock()
        api.get_ipv4.return_value = IPAddressInfo("203.0.113.25")
        api.get_ipv6.side_effect = IPApiError("Unable to retrieve IPv6")
        api.get_location.return_value = LOCATION
        net.get_network_details.return_value = NETWORKS
        scanner.scan.return_value = PORTS
        output = self.run_app(["8"], api, net, scanner)
        self.assertIn("203.0.113.25", output)
        self.assertIn("Tunisia", output)
        self.assertIn("192.168.1.10", output)
        self.assertIn("443", output)

    def test_invalid_choice_does_not_crash(self):
        output = self.run_app(["99"])
        self.assertIn("Invalid choice.", output)


if __name__ == "__main__":
    unittest.main()
