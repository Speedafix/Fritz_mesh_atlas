"""Async client for the documented FRITZ!OS mesh topology interface."""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

import aiohttp

from .digest import authorization_header, parse_challenge
from .topology import MeshTopology, parse_topology

HOSTS_SERVICE = "urn:LanDeviceHosts-com:serviceId:Hosts1"
MESH_ACTION = "X_AVM-DE_GetMeshListPath"


class MeshAtlasError(Exception):
    """Base error."""


class MeshAtlasAuthError(MeshAtlasError):
    """Authentication or permission error."""


class MeshAtlasConnectionError(MeshAtlasError):
    """Network or protocol error."""


class MeshAtlasClient:
    """Read mesh topology via TR-064.

    Flow, as documented by FRITZ!: call Hosts1.X_AVM-DE_GetMeshListPath,
    then fetch the returned path, which serves the topology as JSON.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str,
        password: str,
        *,
        port: int = 49000,
        use_tls: bool = False,
        verify_ssl: bool = False,
    ) -> None:
        self._session = session
        self.host = host.strip()
        self._username = username
        self._password = password
        self.port = port
        self.use_tls = use_tls
        self.verify_ssl = verify_ssl
        self._control_url: str | None = None

    @property
    def _scheme(self) -> str:
        return "https" if self.use_tls else "http"

    @property
    def _base_url(self) -> str:
        host = f"[{self.host}]" if ":" in self.host and not self.host.startswith("[") else self.host
        return f"{self._scheme}://{host}:{self.port}"

    async def async_get_topology(self) -> MeshTopology:
        path = await self._async_mesh_list_path()
        payload = await self._async_fetch_json(path)
        if not isinstance(payload, dict) or "nodes" not in payload:
            raise MeshAtlasConnectionError("Mesh topology response did not contain nodes")
        return parse_topology(payload)

    async def _async_mesh_list_path(self) -> str:
        control_url = await self._async_discover_control_url()
        body = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
            "<s:Body>"
            f'<u:{MESH_ACTION} xmlns:u="{HOSTS_SERVICE}"/>'
            "</s:Body></s:Envelope>"
        )
        text = await self._async_request_text(
            "POST",
            control_url,
            data=body.encode(),
            headers={
                "Content-Type": 'text/xml; charset="utf-8"',
                "SOAPAction": f'"{HOSTS_SERVICE}#{MESH_ACTION}"',
            },
        )
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError as err:
            raise MeshAtlasConnectionError("Invalid TR-064 response") from err
        for element in root.iter():
            if element.tag.rsplit("}", 1)[-1] == "NewX_AVM-DE_MeshListPath" and element.text:
                return element.text.strip()
        raise MeshAtlasConnectionError("FRITZ!Box did not return a mesh list path")

    async def _async_discover_control_url(self) -> str:
        if self._control_url:
            return self._control_url
        text = await self._async_request_text(
            "GET", f"{self._base_url}/tr64desc.xml", authenticated=False
        )
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError as err:
            raise MeshAtlasConnectionError("Invalid TR-064 device description") from err
        for service in root.iter():
            if service.tag.rsplit("}", 1)[-1] != "service":
                continue
            values = {child.tag.rsplit("}", 1)[-1]: (child.text or "").strip() for child in service}
            if values.get("serviceId") == HOSTS_SERVICE and values.get("controlURL"):
                self._control_url = urljoin(f"{self._base_url}/", values["controlURL"])
                return self._control_url
        # Documented service exists on mesh-capable firmware; this fallback is
        # only reached if a firmware omits it from the description document.
        self._control_url = f"{self._base_url}/upnp/control/hosts"
        return self._control_url

    async def _async_fetch_json(self, path: str) -> Any:
        candidates = self._candidate_urls(path)
        last_error: Exception | None = None
        for url in candidates:
            try:
                text = await self._async_request_text("GET", url)
                import json

                return json.loads(text)
            except (MeshAtlasError, ValueError) as err:
                last_error = err
                if isinstance(err, MeshAtlasAuthError):
                    raise
        raise MeshAtlasConnectionError(
            f"Could not fetch mesh topology JSON: {last_error}"
        ) from last_error

    def _candidate_urls(self, path: str) -> list[str]:
        if path.startswith(("http://", "https://")):
            return [path]
        urls = [urljoin(f"{self._base_url}/", path)]
        # The returned Lua path is served by the web interface on some
        # firmware versions and by the TR-064 port on others.
        web_scheme = "https" if self.use_tls else "http"
        web_port = 443 if self.use_tls else 80
        host = f"[{self.host}]" if ":" in self.host and not self.host.startswith("[") else self.host
        web_url = urljoin(f"{web_scheme}://{host}:{web_port}/", path)
        if web_url not in urls:
            urls.append(web_url)
        return urls

    async def _async_request_text(
        self,
        method: str,
        url: str,
        *,
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
        authenticated: bool = True,
    ) -> str:
        request_headers = dict(headers or {})
        try:
            async with asyncio.timeout(20):
                async with self._session.request(
                    method,
                    url,
                    data=data,
                    headers=request_headers,
                    ssl=self.verify_ssl if urlsplit(url).scheme == "https" else None,
                ) as response:
                    text = await response.text()
                    if response.status != 401 or not authenticated:
                        return self._checked_text(response.status, text)
                    challenge = parse_challenge(response.headers.get("WWW-Authenticate", ""))
                if not challenge:
                    raise MeshAtlasAuthError("FRITZ!Box rejected the login")
                request_headers["Authorization"] = authorization_header(
                    username=self._username,
                    password=self._password,
                    method=method,
                    url=url,
                    challenge=challenge,
                )
                async with self._session.request(
                    method,
                    url,
                    data=data,
                    headers=request_headers,
                    ssl=self.verify_ssl if urlsplit(url).scheme == "https" else None,
                ) as response:
                    text = await response.text()
                    return self._checked_text(response.status, text)
        except MeshAtlasError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise MeshAtlasConnectionError(str(err)) from err

    @staticmethod
    def _checked_text(status: int, text: str) -> str:
        if status in (401, 403):
            raise MeshAtlasAuthError("Login failed or the FRITZ!Box user lacks App/Phone rights")
        if status >= 400:
            raise MeshAtlasConnectionError(f"FRITZ!Box returned HTTP {status}")
        return text
