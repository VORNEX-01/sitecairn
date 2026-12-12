import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit

ALLOWED_PORTS = {"http": 80, "https": 443}
BLOCKED_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "metadata",
    "metadata.google.internal",
    "instance-data",
    "instance-data.ec2.internal",
}
BLOCKED_IPS = {"168.63.129.16", "100.100.100.200"}


def _public_ip(ip):
    return ip.is_global and str(ip) not in BLOCKED_IPS


def _is_public_host(host):
    try:
        return _public_ip(ipaddress.ip_address(host.strip("[]")))
    except ValueError:
        pass
    try:
        records = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError):
        return False
    if not records:
        return False
    try:
        return all(
            _public_ip(ipaddress.ip_address(row[4][0].split("%")[0])) for row in records
        )
    except ValueError:
        return False


def normalize_url(raw):
    if not isinstance(raw, str) or len(raw) > 2048:
        raise ValueError("Enter a valid website address.")
    value = raw.strip()
    if not value:
        raise ValueError("Enter a website address.")
    if "://" not in value:
        value = "https://" + value
    parts = urlsplit(value)
    scheme = parts.scheme.lower()
    raw_host = parts.hostname or ""
    if scheme not in ALLOWED_PORTS or not raw_host or parts.username or parts.password:
        raise ValueError("Only public HTTP or HTTPS website addresses are supported.")
    try:
        ip = ipaddress.ip_address(raw_host)
        host = str(ip)
        if not _public_ip(ip):
            raise ValueError("This address is not publicly reachable.")
        netloc = f"[{host}]" if ip.version == 6 else host
    except ValueError as exc:
        if str(exc) == "This address is not publicly reachable.":
            raise
        try:
            host = raw_host.rstrip(".").encode("idna").decode("ascii").lower()
        except UnicodeError:
            raise ValueError("Enter a valid website address.")
        if (
            not host
            or host in BLOCKED_HOSTS
            or host.endswith(
                (".localhost", ".local", ".internal", ".test", ".home", ".lan")
            )
        ):
            raise ValueError("This address is not publicly reachable.")
        netloc = host
        if not _is_public_host(host):
            raise ValueError("This address is not publicly reachable.")
    try:
        port = parts.port
    except ValueError:
        raise ValueError("The website address contains an invalid port.")
    if port not in (None, ALLOWED_PORTS[scheme]):
        raise ValueError("Only standard web ports are allowed.")
    return urlunsplit((scheme, netloc, parts.path or "/", "", ""))
