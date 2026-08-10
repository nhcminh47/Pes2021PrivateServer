import os
import socket
import struct
import unittest
from unittest.mock import patch

import server_config
from server_tcp.main import create_server_list_response
from server_tcp.nclmio import build_observed_nclmio_frame
from server_tcp.utils import get_command_id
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


class NclMioTests(unittest.TestCase):
    def test_command_id_is_derived_from_big_endian_payload_length(self):
        packet = struct.pack(">HHI", 0x90, 0xB0, 1) + bytes(0xB0)
        command_id, payload_length = get_command_id(packet)
        self.assertEqual(payload_length, 0x90)
        self.assertEqual(command_id, 0x2EF4)

    def test_captured_0060_0080_header_is_matchmaking(self):
        packet = bytes.fromhex("0060008000000001") + bytes(144)
        command_id, payload_length = get_command_id(packet)
        self.assertEqual(payload_length, 0x60)
        self.assertEqual(command_id, 0x2E04)

    def test_observed_frame_preserves_lengths_sequence_and_token(self):
        token = bytes(range(16))
        frame = build_observed_nclmio_frame(bytes(96), 7, token)
        self.assertEqual(len(frame), 152)
        self.assertEqual(frame[:8], bytes.fromhex("0060008000000007"))
        self.assertEqual(frame[8:24], token)


if __name__ == "__main__":
    unittest.main()
