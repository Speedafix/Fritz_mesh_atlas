# API notes / Clean-room basis

Mesh Atlas was implemented from public interface documentation, not by
copying or rewriting another Home Assistant integration.

Primary sources:

- FRITZ! interface overview: https://fritz.com/en/pages/interfaces
- FRITZ! TR-064 Hosts service documentation, action
  `X_AVM-DE_GetMeshListPath` (App or Phone rights), returning a path to a Lua
  script that generates JSON mesh topology information.
- FRITZ! Mesh Topology documentation and JSON schema v8.7:
  https://fritz.support/resources/Mesh-Topology.pdf and
  https://fritz.support/resources/Mesh-Topology_Schema_v8.7.json
- Home Assistant developer documentation for config flows, coordinators,
  entities and Lovelace custom cards.

Important schema facts used by the parser:

- A topology contains nodes, node interfaces and node links.
- UIDs are unique within one topology response, but are not guaranteed to
  identify the same element across responses; Mesh Atlas therefore uses MAC
  addresses as stable identity.
- Nodes may exist without active links; those clients are shown offline.
- WLAN links can carry current RX/TX data rates in kbit/s and RCPI signal
  values in dBm; `255` means unknown.
- WLAN interfaces can carry SSID, channel and primary frequency, from which
  the band is derived.

Trademark note: FRITZ! and FRITZ!Box are trademarks of FRITZ! GmbH. This
project is independent and not affiliated with or endorsed by FRITZ! GmbH.
The product name is Mesh Atlas; FRITZ!Box is only used descriptively for
compatibility.
