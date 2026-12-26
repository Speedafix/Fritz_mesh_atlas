from soap import (
    HOSTS_SERVICE_ID,
    HOSTS_SERVICE_TYPE,
    mesh_soap_action,
    mesh_soap_body,
)


def test_mesh_soap_uses_service_type_not_service_id():
    assert HOSTS_SERVICE_ID == "urn:LanDeviceHosts-com:serviceId:Hosts1"
    assert HOSTS_SERVICE_TYPE == "urn:dslforum-org:service:Hosts:1"

    body = mesh_soap_body()
    assert 'xmlns:u="urn:dslforum-org:service:Hosts:1"' in body
    assert HOSTS_SERVICE_ID not in body
    assert (
        mesh_soap_action()
        == '"urn:dslforum-org:service:Hosts:1#X_AVM-DE_GetMeshListPath"'
    )
