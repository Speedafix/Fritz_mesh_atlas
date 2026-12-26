# Mesh Atlas

**Interactive mesh map for FRITZ!Box networks in Home Assistant.**

Mesh Atlas is an independent, clean-room Home Assistant custom integration by
[Speedafix](https://github.com/Speedafix). It reads the documented FRITZ!OS
mesh topology via TR-064 and turns it into a modern, interactive Lovelace
card: mesh nodes as house zones, clients as quality-coloured chips, search,
filters and a detail panel.

> Not affiliated with or endorsed by FRITZ! GmbH. FRITZ! and FRITZ!Box are
> trademarks of FRITZ! GmbH and are used here only to describe compatibility.

## Features

- Config flow in the Home Assistant UI — no YAML, no credentials in chat/files
- Mesh master and repeaters with model, firmware, client counts and uplink
- Clients with attachment node, WLAN/LAN, band, channel, SSID, RX/TX rate,
  signal (dBm) and quality bucket (good / fair / weak / offline)
- Bundled interactive card, auto-registered by the integration:
  - click a node to filter its clients
  - click a client for details
  - search by name, IP or MAC
  - filters: all, WLAN, LAN, weak, offline
  - responsive, light/dark via Home Assistant theme variables
  - visual card editor
- No entity flood: one topology sensor, three count sensors, and device
  trackers only for clients you explicitly select in the options
- Configurable poll interval (default 60 s)

## Requirements

- Home Assistant 2024.12 or newer
- FRITZ!Box with mesh enabled (FRITZ!OS 7.0+; topology schema varies by
  firmware, parser is tolerant to missing fields)
- A FRITZ!Box user with **App** or **Phone** rights for TR-064
- TR-064 access enabled on the FRITZ!Box (home network sharing for apps)

## Installation (HACS custom repository)

1. HACS → Integrations → ⋮ → Custom repositories
2. Add `https://github.com/Speedafix/Fritz_mesh_atlas` as category
   **Integration**
3. Install **Mesh Atlas**, restart Home Assistant
4. Settings → Devices & services → Add integration → **Mesh Atlas**
5. Enter host (default `fritz.box`), username and password of the
   FRITZ!Box user. Port `49000` is plain TR-064; for TLS use port `49443`
   and enable *Use TLS*.

## Card

The card is registered automatically. Add it via the dashboard editor
(search “Mesh Atlas”) or YAML:

```yaml
type: custom:mesh-atlas-card
entity: sensor.mesh_topology
title: Mesh Atlas
show_offline: true
```

Use the topology sensor entity created by the integration (its exact entity
ID depends on your device name).

## Options

Settings → Devices & services → Mesh Atlas → Configure:

- **Poll interval** in seconds (15–3600)
- **Clients with device tracker entities** — select only the devices you
  want as presence trackers (phones, tablets, …)
- **Show offline clients** on the card

## How it works

Documented FRITZ! interface only: TR-064 `Hosts1.X_AVM-DE_GetMeshListPath`
returns a path that serves the mesh topology as JSON (nodes, interfaces,
links). Mesh Atlas parses that schema itself; see
[docs/API.md](docs/API.md) for sources and clean-room notes.

## Privacy

Everything stays local: Home Assistant talks directly to your FRITZ!Box.
Credentials are stored by Home Assistant's config entry storage. MAC/IP
addresses are shown on the card because that is the point of a mesh map —
do not share screenshots publicly without checking them.

## License

MIT — chosen for a small community integration: simple, permissive, and
compatible with HACS. See [LICENSE](LICENSE).

---

# Mesh Atlas (Deutsch)

**Interaktive Mesh-Karte für FRITZ!Box-Netze in Home Assistant.**

Mesh Atlas ist eine eigenständige, clean-room entwickelte Custom Integration
von [Speedafix](https://github.com/Speedafix). Sie liest die dokumentierte
FRITZ!OS-Mesh-Topologie per TR-064 und macht daraus eine moderne,
interaktive Lovelace-Karte: Mesh-Knoten als Haus-Zonen, Clients als
qualitätsgefärbte Chips, Suche, Filter und Detailansicht.

> Keine Verbindung zu und keine Empfehlung durch die FRITZ! GmbH. FRITZ! und
> FRITZ!Box sind Marken der FRITZ! GmbH und werden nur zur Beschreibung der
> Kompatibilität verwendet.

## Funktionen

- Einrichtung über die Home-Assistant-Oberfläche — kein YAML
- Mesh-Master und Repeater mit Modell, Firmware, Gerätezählern und Uplink
- Clients mit Knoten, WLAN/LAN, Band, Kanal, SSID, RX/TX-Rate, Signal
  (dBm) und Qualität (gut / mittel / schwach / offline)
- Mitgelieferte interaktive Karte, automatisch registriert:
  Knoten anklicken filtert, Client anklicken zeigt Details, Suche nach
  Name/IP/MAC, Filter Alle/WLAN/LAN/Schwach/Offline, responsiv,
  hell/dunkel über HA-Theme, visueller Editor
- Keine Entitätenflut: ein Topologie-Sensor, drei Zähler-Sensoren und
  Device-Tracker nur für ausgewählte Clients
- Abfrageintervall einstellbar (Standard 60 s)

## Voraussetzungen

- Home Assistant 2024.12 oder neuer
- FRITZ!Box mit aktivem Mesh (FRITZ!OS 7.0+)
- FRITZ!Box-Benutzer mit **App**- oder **Telefonrechten** für TR-064
- TR-064-Zugriff auf der FRITZ!Box freigegeben

## Installation (HACS Custom Repository)

1. HACS → Integrationen → ⋮ → Benutzerdefinierte Repositories
2. `https://github.com/Speedafix/Fritz_mesh_atlas` als **Integration** hinzufügen
3. **Mesh Atlas** installieren, Home Assistant neu starten
4. Einstellungen → Geräte & Dienste → Integration hinzufügen → **Mesh Atlas**
5. Host (Standard `fritz.box`), Benutzername und Passwort eingeben.
   Port `49000` ist TR-064 ohne TLS; für TLS Port `49443` und
   *TLS verwenden* aktivieren.

## Karte

Die Karte wird automatisch registriert und kann im Dashboard-Editor
(„Mesh Atlas“ suchen) oder per YAML hinzugefügt werden, siehe englischer
Teil oben.

## Optionen

Einstellungen → Geräte & Dienste → Mesh Atlas → Konfigurieren:
Abfrageintervall, Clients mit Device-Tracker-Entitäten und
Offline-Clients auf der Karte anzeigen.

## Lizenz

MIT — bewusst einfach und permissiv für eine kleine Community-Integration.
Siehe [LICENSE](LICENSE).
