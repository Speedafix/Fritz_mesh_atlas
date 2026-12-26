from topology import parse_topology, quality_for


def payload():
    return {
        "schema_version": "8.7",
        "nodes": [
            {
                "uid": "master",
                "device_friendly_name": "Box",
                "device_model": "FRITZ!Box 5690 Pro",
                "device_mac_address": "AA:AA:AA:AA:AA:01",
                "is_meshed": True,
                "mesh_role": "master",
                "ip_addresses": [{"version": "V4", "value": "192.168.178.1/24", "attributes": []}],
                "node_interfaces": [
                    {
                        "uid": "master-wifi",
                        "type": "WLAN",
                        "mac_address": "AA:AA:AA:AA:AA:02",
                        "ssid": "Home",
                        "current_channel": 36,
                        "current_channel_info": {"primary_freq": 5180000},
                        "node_links": [
                            {
                                "uid": "l1",
                                "type": "WLAN",
                                "state": "CONNECTED",
                                "node_1_uid": "master",
                                "node_2_uid": "phone",
                                "node_interface_1_uid": "master-wifi",
                                "node_interface_2_uid": "phone-wifi",
                                "cur_data_rate_rx": 866000,
                                "cur_data_rate_tx": 433000,
                                "rx_rcpi": -55,
                            },
                            {
                                "uid": "l2",
                                "type": "WLAN",
                                "state": "CONNECTED",
                                "node_1_uid": "master",
                                "node_2_uid": "repeater",
                                "node_interface_1_uid": "master-wifi",
                                "node_interface_2_uid": "rep-wifi",
                                "cur_data_rate_rx": 1200000,
                                "cur_data_rate_tx": 1200000,
                                "rx_rcpi": -48,
                            },
                        ],
                    }
                ],
            },
            {
                "uid": "repeater",
                "device_friendly_name": "Repeater OG",
                "device_model": "FRITZ!Repeater",
                "device_mac_address": "BB:BB:BB:BB:BB:01",
                "is_meshed": True,
                "mesh_role": "slave",
                "node_interfaces": [
                    {
                        "uid": "rep-wifi",
                        "type": "WLAN",
                        "mac_address": "BB:BB:BB:BB:BB:02",
                        "ssid": "Home",
                        "current_channel": 6,
                        "current_channel_info": {"primary_freq": 2437000},
                        "node_links": [
                            {
                                "uid": "l3",
                                "type": "WLAN",
                                "state": "CONNECTED",
                                "node_1_uid": "repeater",
                                "node_2_uid": "weak",
                                "node_interface_1_uid": "rep-wifi",
                                "node_interface_2_uid": "weak-wifi",
                                "cur_data_rate_rx": 24000,
                                "cur_data_rate_tx": 24000,
                                "rx_rcpi": -84,
                            }
                        ],
                    }
                ],
            },
            {
                "uid": "phone",
                "device_friendly_name": "Pixel",
                "device_mac_address": "CC:CC:CC:CC:CC:01",
                "device_class": "SMARTPHONE",
                "node_interfaces": [
                    {
                        "uid": "phone-wifi",
                        "type": "WLAN",
                        "mac_address": "CC:CC:CC:CC:CC:02",
                        "node_links": [],
                    }
                ],
            },
            {
                "uid": "weak",
                "device_friendly_name": "Kamera",
                "device_mac_address": "DD:DD:DD:DD:DD:01",
                "node_interfaces": [
                    {
                        "uid": "weak-wifi",
                        "type": "WLAN",
                        "mac_address": "DD:DD:DD:DD:DD:02",
                        "node_links": [],
                    }
                ],
            },
            {
                "uid": "offline",
                "device_friendly_name": "Altgerät",
                "device_mac_address": "EE:EE:EE:EE:EE:01",
                "node_interfaces": [],
            },
        ],
    }


def test_parse_nodes_clients_and_quality():
    topology = parse_topology(payload())
    assert topology.master_name == "Box"
    assert [node.name for node in topology.nodes] == ["Box", "Repeater OG"]
    assert topology.nodes[1].uplink["node_name"] == "Box"
    clients = {client.name: client for client in topology.clients}
    assert clients["Pixel"].node_name == "Box"
    assert clients["Pixel"].band == "5 GHz"
    assert clients["Pixel"].rx_mbps == 866.0
    assert clients["Pixel"].quality == "good"
    assert clients["Kamera"].quality == "weak"
    assert clients["Altgerät"].connected is False
    assert topology.as_dict()["counts"] == {
        "nodes": 2,
        "clients": 3,
        "connected": 2,
        "weak": 1,
        "wifi": 2,
        "lan": 0,
    }


def test_quality_buckets():
    assert quality_for(-80, 900, True) == "weak"
    assert quality_for(-70, 900, True) == "fair"
    assert quality_for(None, 30, True) == "weak"
    assert quality_for(-40, 900, False) == "offline"
