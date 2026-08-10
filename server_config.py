import ipaddress
import os
import socket


def env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_port(name, default):
    value = int(os.getenv(name, default))
    if not 1 <= value <= 65535:
        raise ValueError(f"{name} must be between 1 and 65535")
    return value


def _tailscale_ipv4_candidates():
    candidates = set()
    try:
        for result in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            candidates.add(result[4][0])
    except socket.gaierror:
        pass

    # host.docker.internal makes the Windows host's Tailscale address visible
    # when Docker Desktop propagates it through DNS.
    try:
        for result in socket.getaddrinfo("host.docker.internal", None, socket.AF_INET):
            candidates.add(result[4][0])
    except socket.gaierror:
        pass

    for candidate in sorted(candidates):
        try:
            if ipaddress.ip_address(candidate) in ipaddress.ip_network("100.64.0.0/10"):
                yield candidate
        except ValueError:
            continue


def advertised_ipv4():
    explicit = os.getenv("TAILSCALE_ADVERTISE_IP") or os.getenv("ADVERTISE_IP")
    if explicit:
        address = ipaddress.ip_address(explicit)
        if address.version != 4:
            raise ValueError("TAILSCALE_ADVERTISE_IP/ADVERTISE_IP must be IPv4")
        if env_bool("TAILSCALE_ENABLED") and address not in ipaddress.ip_network("100.64.0.0/10"):
            raise ValueError("TAILSCALE_ADVERTISE_IP must be in Tailscale CGNAT range 100.64.0.0/10")
        return str(address)

    if env_bool("TAILSCALE_ENABLED"):
        detected = next(_tailscale_ipv4_candidates(), None)
        if detected:
            return detected
        raise RuntimeError(
            "TAILSCALE_ENABLED is set but no 100.64.0.0/10 address was detected; "
            "set TAILSCALE_ADVERTISE_IP explicitly (recommended with Docker Desktop)"
        )

    return "127.0.0.1"


BIND_HOST = os.getenv("BIND_HOST", "0.0.0.0")
TCP_PORT = env_port("TCP_PORT", 10000)
TCP_ADVERTISE_PORT = env_port("TCP_ADVERTISE_PORT", TCP_PORT)
UDP_PORT = env_port("UDP_PORT", 5730)
HTTP_PORT = env_port("HTTP_PORT", os.getenv("PORT", 5000))
DB_PATH = os.getenv("DB_PATH", "pes2021.db")
PROTOCOL_TRACE = env_bool("PROTOCOL_TRACE")
