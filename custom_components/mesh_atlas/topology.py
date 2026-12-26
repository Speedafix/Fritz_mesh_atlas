"""Clean-room parser for the documented FRITZ!OS mesh topology JSON.

Implemented from FRITZ!'s public interface documentation and JSON schema.
This module intentionally has no Home Assistant imports so it can be unit
tested in isolation.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

UNKNOWN_SIGNAL = 255


def _clean_mac(value: Any) -> str:
    return str(value or "").strip().upper()


def _rate_mbps(value: Any) -> float | None:
    try:
        rate = int(value)
    except (TypeError, ValueError):
        return None
    if rate <= 0:
        return None
    return round(rate / 1000, 1)


def _signal_dbm(value: Any) -> int | None:
    try:
        signal = int(value)
    except (TypeError, ValueError):
        return None
    if signal == UNKNOWN_SIGNAL or signal == 0:
        return None
    # FRITZ!OS reports RCPI as a negative dBm value in current schemas.
    return signal if signal < 0 else -signal


def _band(interface: dict[str, Any] | None) -> str | None:
    if not interface or interface.get("type") != "WLAN":
        return None
    info = interface.get("current_channel_info") or {}
    freq_khz = info.get("primary_freq")
    try:
        freq_ghz = int(freq_khz) / 1_000_000
    except (TypeError, ValueError):
        channel = interface.get("current_channel")
        try:
            channel = int(channel)
        except (TypeError, ValueError):
            return None
        if 1 <= channel <= 14:
            return "2.4 GHz"
        if channel >= 233:
            return "6 GHz"
        return "5 GHz"
    if freq_ghz < 3:
        return "2.4 GHz"
    if freq_ghz < 5.9:
        return "5 GHz"
    return "6 GHz"


def quality_for(signal_dbm: int | None, rate_mbps: float | None, connected: bool) -> str:
    """Return a small, UI-friendly quality bucket."""
    if not connected:
        return "offline"
    if signal_dbm is not None:
        if signal_dbm <= -78:
            return "weak"
        if signal_dbm <= -68:
            return "fair"
        return "good"
    if rate_mbps is not None:
        if rate_mbps < 50:
            return "weak"
        if rate_mbps < 200:
            return "fair"
    return "good"


@dataclass(slots=True)
class MeshNode:
    id: str
    name: str
    model: str | None
    firmware: str | None
    mac: str
    role: str
    is_meshed: bool
    ip_addresses: list[str] = field(default_factory=list)
    client_count: int = 0
    wifi_count: int = 0
    lan_count: int = 0
    weak_count: int = 0
    uplink: dict[str, Any] | None = None


@dataclass(slots=True)
class MeshClient:
    id: str
    name: str
    mac: str
    model: str | None
    device_class: str | None
    connected: bool
    node_id: str | None
    node_name: str | None
    connection_type: str | None
    band: str | None
    channel: int | None
    ssid: str | None
    rx_mbps: float | None
    tx_mbps: float | None
    signal_dbm: int | None
    quality: str
    last_connected: int | None
    ip_addresses: list[str] = field(default_factory=list)


@dataclass(slots=True)
class MeshTopology:
    schema_version: str | None
    master_id: str | None
    master_name: str | None
    master_mac: str | None
    nodes: list[MeshNode]
    clients: list[MeshClient]

    @property
    def connected_clients(self) -> list[MeshClient]:
        return [client for client in self.clients if client.connected]

    @property
    def weak_clients(self) -> list[MeshClient]:
        return [client for client in self.clients if client.quality == "weak"]

    def as_card_dict(self) -> dict[str, Any]:
        """Compact payload for state attributes (16 KB HA limit).

        Clients/nodes are positional lists; the card expands them.
        Client: id,name,connected,node_id,node_name,type,band,channel,
        ssid,rx,tx,signal,quality,mac,ips
        Node: id,name,model,firmware,role,client,wifi,lan,weak,uplink
        """
        return {
            "master_name": self.master_name,
            "nodes": [
                [n.id, n.name, n.model, n.firmware, n.role, n.client_count,
                 n.wifi_count, n.lan_count, n.weak_count, n.uplink]
                for n in self.nodes
            ],
            "clients": [
                [c.id, c.name, c.connected, c.node_id, None,
                 c.connection_type, c.band, c.channel, c.ssid, c.rx_mbps,
                 c.tx_mbps, c.signal_dbm, c.quality, None, c.ip_addresses]
                for c in self.clients
            ],
            "counts": {
                "nodes": len(self.nodes),
                "clients": len(self.clients),
                "connected": len(self.connected_clients),
                "weak": len(self.weak_clients),
                "wifi": sum(1 for c in self.connected_clients if c.connection_type == "WLAN"),
                "lan": sum(1 for c in self.connected_clients if c.connection_type == "LAN"),
            },
        }

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "master_id": self.master_id,
            "master_name": self.master_name,
            "master_mac": self.master_mac,
            "nodes": [asdict(node) for node in self.nodes],
            "clients": [asdict(client) for client in self.clients],
            "counts": {
                "nodes": len(self.nodes),
                "clients": len(self.clients),
                "connected": len(self.connected_clients),
                "weak": len(self.weak_clients),
                "wifi": sum(1 for c in self.connected_clients if c.connection_type == "WLAN"),
                "lan": sum(1 for c in self.connected_clients if c.connection_type == "LAN"),
            },
        }


def _node_name(raw: dict[str, Any]) -> str:
    return (
        raw.get("device_friendly_name")
        or raw.get("device_name")
        or raw.get("device_model")
        or _clean_mac(raw.get("device_mac_address"))
        or "Unknown device"
    )


def _ip_addresses(raw: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for item in raw.get("ip_addresses") or []:
        if isinstance(item, dict) and item.get("value"):
            value = str(item["value"]).split("/", 1)[0]
            if value not in result:
                result.append(value)
    return result


def parse_topology(payload: dict[str, Any]) -> MeshTopology:
    """Parse FRITZ!OS mesh topology JSON into nodes and clients.

    UIDs are only used within this one payload, as documented by FRITZ!;
    stable identity for entities is the MAC address.
    """
    raw_nodes = [node for node in payload.get("nodes") or [] if isinstance(node, dict)]
    by_uid = {str(node.get("uid")): node for node in raw_nodes if node.get("uid")}

    interfaces: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    links: dict[tuple[str, str, str], dict[str, Any]] = {}
    for node in raw_nodes:
        for interface in node.get("node_interfaces") or []:
            if not isinstance(interface, dict):
                continue
            if interface.get("uid"):
                interfaces[str(interface["uid"])] = (node, interface)
            for link in interface.get("node_links") or []:
                if not isinstance(link, dict):
                    continue
                a = str(link.get("node_1_uid") or "")
                b = str(link.get("node_2_uid") or "")
                if not a or not b or a == b:
                    continue
                key = (*sorted((a, b)), str(link.get("type") or "unknown"))
                existing = links.get(key)
                # The same link is normally listed from both ends. Prefer a
                # connected copy and then the copy with the richer rates.
                if existing is None or _link_score(link) > _link_score(existing):
                    links[key] = link

    mesh_uids = {
        str(node["uid"])
        for node in raw_nodes
        if node.get("uid")
        and (node.get("is_meshed") or node.get("mesh_role") in {"master", "slave"})
    }
    # Fallback for older firmware: the node with the most connected links is
    # treated as the single access point rather than showing an empty map.
    if not mesh_uids and raw_nodes:
        degree: dict[str, int] = {}
        for link in links.values():
            if link.get("state") == "CONNECTED":
                for uid in (str(link.get("node_1_uid")), str(link.get("node_2_uid"))):
                    degree[uid] = degree.get(uid, 0) + 1
        if degree:
            mesh_uids = {max(degree, key=degree.get)}

    master_raw = next(
        (node for node in raw_nodes if node.get("mesh_role") == "master"),
        by_uid.get(next(iter(mesh_uids), ""), None),
    )

    nodes: dict[str, MeshNode] = {}
    for uid in mesh_uids:
        raw = by_uid[uid]
        mac = _clean_mac(raw.get("device_mac_address"))
        nodes[uid] = MeshNode(
            id=mac or uid,
            name=_node_name(raw),
            model=raw.get("device_model"),
            firmware=raw.get("device_firmware_version"),
            mac=mac,
            role=str(raw.get("mesh_role") or "unknown"),
            is_meshed=bool(raw.get("is_meshed")),
            ip_addresses=_ip_addresses(raw),
        )

    # Uplinks between mesh nodes.
    for link in links.values():
        if link.get("state") != "CONNECTED":
            continue
        a, b = str(link.get("node_1_uid")), str(link.get("node_2_uid"))
        if a not in mesh_uids or b not in mesh_uids:
            continue
        for uid, peer_uid in ((a, b), (b, a)):
            if nodes[uid].role == "master":
                continue
            iface_uid = link.get("node_interface_1_uid" if uid == a else "node_interface_2_uid")
            iface = interfaces.get(str(iface_uid), (None, {}))[1]
            nodes[uid].uplink = {
                "node_id": nodes[peer_uid].id,
                "node_name": nodes[peer_uid].name,
                "connection_type": link.get("type"),
                "band": _band(iface),
                "rx_mbps": _rate_mbps(link.get("cur_data_rate_rx")),
                "tx_mbps": _rate_mbps(link.get("cur_data_rate_tx")),
                "signal_dbm": _signal_dbm(link.get("rx_rcpi")),
            }

    clients: list[MeshClient] = []
    for raw in raw_nodes:
        uid = str(raw.get("uid") or "")
        if not uid or uid in mesh_uids:
            continue
        candidates: list[tuple[int, dict[str, Any], str]] = []
        for link in links.values():
            a, b = str(link.get("node_1_uid")), str(link.get("node_2_uid"))
            if uid == a and b in mesh_uids:
                candidates.append((_link_score(link), link, b))
            elif uid == b and a in mesh_uids:
                candidates.append((_link_score(link), link, a))
        candidates.sort(key=lambda item: item[0], reverse=True)

        connected = False
        node_id = node_name = connection_type = band = ssid = None
        channel = rx = tx = signal = last_connected = None
        if candidates:
            _, link, peer_uid = candidates[0]
            connected = link.get("state") == "CONNECTED"
            peer_iface_uid = link.get(
                "node_interface_2_uid"
                if str(link.get("node_1_uid")) == uid
                else "node_interface_1_uid"
            )
            peer_iface = interfaces.get(str(peer_iface_uid), (None, {}))[1]
            node_id = nodes[peer_uid].id
            node_name = nodes[peer_uid].name
            connection_type = str(link.get("type") or "unknown")
            band = _band(peer_iface)
            ssid = peer_iface.get("ssid") or None
            channel = peer_iface.get("current_channel")
            rx = _rate_mbps(link.get("cur_data_rate_rx"))
            tx = _rate_mbps(link.get("cur_data_rate_tx"))
            signal = _signal_dbm(link.get("rx_rcpi"))
            if signal is None:
                signal = _signal_dbm(link.get("tx_rcpi"))
            last_connected = link.get("last_connected")
            if connected:
                node = nodes[peer_uid]
                node.client_count += 1
                if connection_type == "WLAN":
                    node.wifi_count += 1
                elif connection_type == "LAN":
                    node.lan_count += 1

        quality = quality_for(signal, max(rx or 0, tx or 0) or None, connected)
        if connected and quality == "weak" and candidates:
            nodes[candidates[0][2]].weak_count += 1
        mac = _clean_mac(raw.get("device_mac_address"))
        clients.append(
            MeshClient(
                id=mac or uid,
                name=_node_name(raw),
                mac=mac,
                model=raw.get("device_model"),
                device_class=raw.get("device_class_user") or raw.get("device_class"),
                connected=connected,
                node_id=node_id if connected else None,
                node_name=node_name if connected else None,
                connection_type=connection_type if connected else None,
                band=band if connected else None,
                channel=channel if connected else None,
                ssid=ssid if connected else None,
                rx_mbps=rx if connected else None,
                tx_mbps=tx if connected else None,
                signal_dbm=signal if connected else None,
                quality=quality,
                last_connected=last_connected,
                ip_addresses=_ip_addresses(raw),
            )
        )

    ordered_nodes = sorted(
        nodes.values(), key=lambda node: (node.role != "master", node.name.casefold())
    )
    clients.sort(key=lambda client: (not client.connected, client.name.casefold()))
    return MeshTopology(
        schema_version=payload.get("schema_version"),
        master_id=nodes[str(master_raw["uid"])].id
        if master_raw and str(master_raw.get("uid")) in nodes
        else None,
        master_name=_node_name(master_raw) if master_raw else None,
        master_mac=_clean_mac(master_raw.get("device_mac_address")) if master_raw else None,
        nodes=ordered_nodes,
        clients=clients,
    )


def _link_score(link: dict[str, Any]) -> int:
    score = 1_000_000 if link.get("state") == "CONNECTED" else 0
    score += int(link.get("cur_data_rate_rx") or 0) // 1000
    score += int(link.get("cur_data_rate_tx") or 0) // 1000
    signal = _signal_dbm(link.get("rx_rcpi"))
    if signal is not None:
        score += signal + 100
    return score
