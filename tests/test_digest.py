from digest import authorization_header, parse_challenge


def test_digest_header_is_deterministic_with_cnonce():
    challenge = parse_challenge('Digest realm="FRITZ!Box", nonce="abc", qop="auth", opaque="xyz"')
    header = authorization_header(
        username="user",
        password="secret",
        method="POST",
        url="http://fritz.box:49000/upnp/control/hosts",
        challenge=challenge,
        cnonce="12345678",
    )
    assert header.startswith("Digest ")
    assert 'uri="/upnp/control/hosts"' in header
    assert "qop=auth" in header
    assert 'opaque="xyz"' in header
    assert "secret" not in header
