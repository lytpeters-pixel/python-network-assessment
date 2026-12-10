"""Compare approved and observed service inventories without network access."""

from dataclasses import dataclass
from ipaddress import ip_address, ip_network
import json
from pathlib import Path

LAB_NETWORKS = tuple(map(ip_network, [
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "::1/128", "fc00::/7",
]))


@dataclass(frozen=True, order=True)
class Endpoint:
    address: str
    transport: str
    port: int


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def load_inventory(path: Path):
    with path.open("rb") as source:
        data = source.read(1_048_577)
    if len(data) > 1_048_576:
        raise ValueError("inventory exceeds 1 MiB")
    document = json.loads(data, object_pairs_hook=unique_fields)
    if (not isinstance(document, dict) or set(document) != {"scope", "services"}
            or document["scope"] != "local-lab" or not isinstance(document["services"], list)):
        raise ValueError("expected a local-lab scope and services array")
    services = {}
    for index, item in enumerate(document["services"], 1):
        try:
            if not isinstance(item, dict) or set(item) != {"address", "transport", "port", "name"}:
                raise ValueError("expected address, transport, port and name")
            raw_address = item["address"]
            if not isinstance(raw_address, str) or "%" in raw_address:
                raise ValueError("expected an IP literal without a zone identifier")
            address = ip_address(raw_address)
            if not any(address in network for network in LAB_NETWORKS):
                raise ValueError("address lies outside the local lab policy")
            port = item["port"]
            if type(port) is not int or not 1 <= port <= 65_535:
                raise ValueError("port must be an integer from 1 through 65535")
            transport = item["transport"]
            if transport not in ("tcp", "udp"):
                raise ValueError("transport must be tcp or udp")
            name = item["name"]
            if not isinstance(name, str) or not name.strip():
                raise ValueError("name must be a nonempty string")
            endpoint = Endpoint(str(address), transport, port)
            if endpoint in services:
                raise ValueError("duplicate endpoint")
            services[endpoint] = name.strip()
        except ValueError as exc:
            raise ValueError(f"service {index}: {exc}") from exc
    return services


def compare(approved, observed):
    results = []
    for endpoint in sorted(approved.keys() | observed.keys()):
        expected = approved.get(endpoint)
        actual = observed.get(endpoint)
        if expected is None:
            status = "unexpected"
            action = "Confirm ownership and remove or restrict an unapproved listener."
        elif actual is None:
            status = "missing"
            action = "Check snapshot completeness and verify whether the approved service should be present."
        elif expected != actual:
            status = "label_changed"
            action = "Confirm listener identity with the owner and reconcile the inventory."
        else:
            status = "matched"
            action = ""
        results.append({"address": endpoint.address, "transport": endpoint.transport,
                        "port": endpoint.port, "expected": expected, "observed": actual,
                        "status": status, "recommendation": action})
    return results
