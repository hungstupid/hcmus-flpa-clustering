import ssl
from hashlib import sha256
from io import BytesIO

import certifi
import pytest

from flpa.data import _snap_file


def test_snap_verifies_tls_and_hash_before_writing_cache(tmp_path, monkeypatch):
    filename = "fixture.gz"
    content = b"pinned SNAP fixture"
    digest = sha256(content).hexdigest()
    requests = []

    def fetch(url, *, timeout, context):
        assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
        requests.append(url)
        return BytesIO(content)

    monkeypatch.setenv("FLPA_CA_BUNDLE", certifi.where())
    monkeypatch.setattr("flpa.data.urlopen", fetch)
    assert _snap_file(tmp_path, filename, digest) == content
    assert _snap_file(tmp_path, filename, digest) == content
    assert len(requests) == 1
    with pytest.raises(ValueError, match="cached SNAP file"):
        _snap_file(tmp_path, filename, "0" * 64)
    with pytest.raises(ValueError, match="SNAP download"):
        _snap_file(tmp_path, "another.gz", "0" * 64)
    assert len(requests) == 2
    assert not (tmp_path / "another.gz").exists()
