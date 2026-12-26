"""TR-064 SOAP identifiers for the FRITZ!Box Hosts service."""

HOSTS_SERVICE_ID = "urn:LanDeviceHosts-com:serviceId:Hosts1"
HOSTS_SERVICE_TYPE = "urn:dslforum-org:service:Hosts:1"
MESH_ACTION = "X_AVM-DE_GetMeshListPath"


def mesh_soap_body() -> str:
    """Build the GetMeshListPath SOAP envelope.

    The XML namespace is the service *type*. The service *ID* only identifies
    the service in the TR-064 device description and must not be used here.
    """
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
        's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
        "<s:Body>"
        f'<u:{MESH_ACTION} xmlns:u="{HOSTS_SERVICE_TYPE}"/>'
        "</s:Body></s:Envelope>"
    )


def mesh_soap_action() -> str:
    """Return the SOAPAction header value for GetMeshListPath."""
    return f'"{HOSTS_SERVICE_TYPE}#{MESH_ACTION}"'
