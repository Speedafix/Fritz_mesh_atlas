"""Small HTTP Digest helper (RFC 7616, MD5) for TR-064 requests."""

from __future__ import annotations

import hashlib
import re
import secrets
from urllib.parse import urlsplit


def parse_challenge(header: str) -> dict[str, str]:
    """Parse a WWW-Authenticate Digest challenge."""
    if not header.lower().startswith("digest "):
        return {}
    return {
        match.group(1).lower(): match.group(2) or match.group(3)
        for match in re.finditer(r"(\w+)=(?:\"([^\"]*)\"|([^,]+))", header[7:])
    }


def authorization_header(
    *,
    username: str,
    password: str,
    method: str,
    url: str,
    challenge: dict[str, str],
    cnonce: str | None = None,
    nonce_count: int = 1,
) -> str:
    """Build a Digest Authorization header for one request."""
    realm = challenge.get("realm", "")
    nonce = challenge.get("nonce", "")
    qop = challenge.get("qop", "").split(",")[0].strip()
    uri = urlsplit(url).path or "/"
    query = urlsplit(url).query
    if query:
        uri = f"{uri}?{query}"

    def md5(value: str) -> str:
        return hashlib.md5(value.encode()).hexdigest()  # noqa: S324 - protocol requirement

    ha1 = md5(f"{username}:{realm}:{password}")
    ha2 = md5(f"{method.upper()}:{uri}")
    parts = [
        f'username="{username}"',
        f'realm="{realm}"',
        f'nonce="{nonce}"',
        f'uri="{uri}"',
    ]
    if qop:
        cnonce = cnonce or secrets.token_hex(8)
        nc = f"{nonce_count:08x}"
        response = md5(f"{ha1}:{nonce}:{nc}:{cnonce}:{qop}:{ha2}")
        parts.extend([f"qop={qop}", f"nc={nc}", f'cnonce="{cnonce}"'])
    else:
        response = md5(f"{ha1}:{nonce}:{ha2}")
    parts.append(f'response="{response}"')
    if challenge.get("opaque"):
        parts.append(f'opaque="{challenge["opaque"]}"')
    return "Digest " + ", ".join(parts)
