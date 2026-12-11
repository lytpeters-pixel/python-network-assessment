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


@dataclass(frozen=True)
class Service:
    name: str
    exposure: str = "unknown"
    criticality: str = "unknown"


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
            required = {"address", "transport", "port", "name"}
            if (not isinstance(item, dict) or not required <= item.keys()
                    or item.keys() - (required | {"exposure", "criticality"})):
                raise ValueError("expected an endpoint, name and optional exposure/criticality")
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
            exposure = item.get("exposure", "unknown")
            criticality = item.get("criticality", "unknown")
            if exposure not in ("unknown", "loopback", "isolated", "shared-lab"):
                raise ValueError("invalid declared exposure")
            if criticality not in ("unknown", "normal", "critical"):
                raise ValueError("invalid declared criticality")
            if address.is_loopback and exposure not in ("unknown", "loopback"):
                raise ValueError("loopback endpoint cannot have a network exposure declaration")
            if not address.is_loopback and exposure == "loopback":
                raise ValueError("loopback exposure requires a loopback address")
            services[endpoint] = Service(name.strip(), exposure, criticality)
        except ValueError as exc:
            raise ValueError(f"service {index}: {exc}") from exc
    return services


def compare(approved, observed):
    results = []
    for endpoint in sorted(approved.keys() | observed.keys()):
        expected = approved.get(endpoint)
        actual = observed.get(endpoint)
        changed = []
        if expected and actual:
            changed = [
                field for field in ("exposure", "criticality")
                if getattr(expected, field) != getattr(actual, field)
            ]
        if expected is None:
            status = "unexpected"
            priority = "high" if actual.exposure == "shared-lab" else "medium"
            action = "Confirm ownership and remove or restrict an unapproved listener."
        elif actual is None:
            status = "missing"
            priority = "high" if expected.criticality == "critical" else "low"
            action = "Check snapshot completeness and verify whether the approved service should be present."
        elif expected.name != actual.name:
            status = "label_changed"
            priority = "medium" if changed or expected.criticality == "critical" else "low"
            action = "Confirm listener identity and declared settings with the owner."
        elif changed:
            status = "configuration_changed"
            priority = "high" if actual.exposure == "shared-lab" and expected.exposure != "unknown" else "medium"
            action = "Reconcile declared settings with trusted owner evidence and the intended lab boundary."
        else:
            status, priority, action = "matched", "none", ""
        results.append({
            "address": endpoint.address, "transport": endpoint.transport, "port": endpoint.port,
            "expected": expected.name if expected else None, "observed": actual.name if actual else None,
            "status": status, "priority": priority, "configuration_drift": changed,
            "declared_exposure": actual.exposure if actual else None,
            "recommendation": action,
        })
    return results
