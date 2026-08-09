import os
import socket
import struct
import unittest
from unittest.mock import patch

import server_config
from server_tcp.main import create_server_list_response
from server_udp.stun_server import MAGIC_COOKIE, handle_stun_request


class ConfigurationTests(unittest.TestCase):
    def test_explicit_tailscale_address(self):
        with patch.dict(os.environ, {"TAILSCALE_ENABLED": "true", "TAILSCALE_ADVERTISE_IP": "100.100.20.30"}, clear=False):
            self.assertEqual(server_config.advertised_ipv4(), "100.100.20.30")

    def test_rejects_non_tailscale_address_when_enabled(self):
        with patch.dict(os.environ, {"TAILSCALE_ENABLED": "true", "TAILSCALE_ADVERTISE_IP": "192.168.1.2"}, clear=False):
            with self.assertRaises(ValueError):
                server_config.advertised_ipv4()

    def test_server_list_uses_advertised_address(self):
        payload = create_server_list_response("100.100.20.30")
        self.assertEqual(len(payload), 128)
        self.assertEqual(socket.inet_ntoa(payload[16:20]), "100.100.20.30")


class StunTests(unittest.TestCase):
    def test_binding_response(self):
        transaction_id = b"123456789012"
        request = struct.pack(">HHI", 1, 0, MAGIC_COOKIE) + transaction_id
        response = handle_stun_request(request, ("100.100.20.31", 40000))
        self.assertEqual(struct.unpack(">H", response[:2])[0], 0x0101)
        self.assertEqual(response[8:20], transaction_id)


if __name__ == "__main__":
    unittest.main()
