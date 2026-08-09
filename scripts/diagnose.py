import argparse
import http.client
import socket
import struct
import sys


MAGIC_COOKIE = 0x2112A442


def check_tcp(host, port, timeout):
    with socket.create_connection((host, port), timeout=timeout):
        return f"TCP {host}:{port} reachable"


def check_http(host, port, timeout):
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    connection.request("GET", "/healthz")
    response = connection.getresponse()
    response.read()
    connection.close()
    if response.status != 200:
        raise RuntimeError(f"HTTP health returned {response.status}")
    return f"HTTP {host}:{port}/healthz healthy"


def check_stun(host, port, timeout):
    transaction_id = b"PES2021CHECK"
    request = struct.pack(">HHI", 0x0001, 0, MAGIC_COOKIE) + transaction_id
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.settimeout(timeout)
        client.sendto(request, (host, port))
        response, _ = client.recvfrom(1024)
    if len(response) < 20 or struct.unpack(">H", response[:2])[0] != 0x0101:
        raise RuntimeError("invalid STUN binding response")
    if response[8:20] != transaction_id:
        raise RuntimeError("STUN transaction ID mismatch")
    return f"UDP STUN {host}:{port} responded"


def main():
    parser = argparse.ArgumentParser(description="Check PES emulator process reachability")
    parser.add_argument("--host", required=True, help="server Tailscale IP or hostname")
    parser.add_argument("--tcp-port", type=int, default=10000)
    parser.add_argument("--udp-port", type=int, default=5730)
    parser.add_argument("--http-port", type=int, default=5000)
    parser.add_argument("--timeout", type=float, default=3)
    parser.add_argument("--skip-tcp", action="store_true")
    parser.add_argument("--skip-udp", action="store_true")
    parser.add_argument("--skip-http", action="store_true")
    args = parser.parse_args()

    checks = []
    if not args.skip_tcp:
        checks.append(lambda: check_tcp(args.host, args.tcp_port, args.timeout))
    if not args.skip_udp:
        checks.append(lambda: check_stun(args.host, args.udp_port, args.timeout))
    if not args.skip_http:
        checks.append(lambda: check_http(args.host, args.http_port, args.timeout))

    failures = 0
    for check in checks:
        try:
            print(f"[OK] {check()}")
        except Exception as error:
            failures += 1
            print(f"[FAIL] {error}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
