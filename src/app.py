
from ipaddress import ip_interface

from .cli import CLI
from .ip_address_info import IPAddressInfo
from .ip_api_client import IPApiClient, IPApiError
from .network_info import NetworkInfo
from .port_scanner import PortScanner


class IPApplication:

    def __init__(self):
        self.api = IPApiClient()
        self.cli = CLI()
        self.network = NetworkInfo()
        self.scanner = PortScanner()

    def _safe(self, action):
        try:
            action()
        except (IPApiError, ValueError, OSError) as error:
            self.cli.show_error(error)

    def _show_ipv4(self):
        info = self.api.get_ipv4()
        self.cli.show_ip(info)

    def _show_ipv6(self):
        info = self.api.get_ipv6()
        self.cli.show_ip(info)

    def _show_location(self):
        location = self.api.get_location()
        self.cli.show_location(location)

    def _show_network(self):
        networks = self.network.get_network_details()

        if not networks:
            self.cli.show_message("No IPv4 interfaces found.")

        for interface in networks:
            self.cli.show_local_network(interface)

    def _show_subnet(self):
        value = input("Enter IPv4/CIDR: ").strip()
        interface = ip_interface(value)

        info = IPAddressInfo(str(interface.ip))
        details = info.subnet_details(
            interface.network.prefixlen
        )

        self.cli.show_subnet(details)

    def _show_ports(self):
        ports = self.scanner.scan()
        self.cli.show_ports(ports)

    def _show_report(self):
        report = {
            "ipv4": None,
            "ipv6": None,
            "location": None,
            "networks": [],
            "ports": None,
            "errors": [],
        }

        for key, action in (
            ("ipv4", self.api.get_ipv4),
            ("ipv6", self.api.get_ipv6),
        ):
            try:
                report[key] = action()
            except (IPApiError, ValueError, OSError) as error:
                report["errors"].append(str(error))

        if report["ipv4"] is not None:
            try:
                report["location"] = self.api.get_location(
                    report["ipv4"].address
                )
            except (IPApiError, ValueError, OSError) as error:
                report["errors"].append(str(error))

        for key, action in (
            ("networks", self.network.get_network_details),
            ("ports", self.scanner.scan),
        ):
            try:
                report[key] = action()
            except (ValueError, OSError) as error:
                report["errors"].append(str(error))

        self.cli.show_report(report)

    def run(self):
        while True:
            try:
                choice = self.cli.ask_choice()

                if choice == "0":
                    self.cli.show_message("Goodbye!")
                    break

                elif choice == "1":
                    self._safe(self._show_ipv4)

                elif choice == "2":
                    self._safe(self._show_ipv6)

                elif choice == "3":
                    self._safe(self._show_ipv4)
                    self._safe(self._show_ipv6)

                elif choice == "4":
                    self._safe(self._show_location)

                elif choice == "5":
                    self._safe(self._show_network)

                elif choice == "6":
                    self._safe(self._show_subnet)

                elif choice == "7":
                    self._safe(self._show_ports)

                elif choice == "8":
                    self._safe(self._show_report)

                else:
                    self.cli.show_message("Invalid choice.")

            except (EOFError, KeyboardInterrupt):
                self.cli.show_message("\nGoodbye!")
                break
