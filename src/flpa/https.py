"""Verified HTTPS contexts for fetching content-addressed benchmark inputs."""

import os
import ssl
import sys


def download_context():
    """Return a verified client context backed by the system CA store.

    If ``FLPA_CA_BUNDLE`` is set, add its PEM root certificates to the trust
    store. Invalid paths and invalid PEM propagate as configuration errors.
    """
    if sys.version_info >= (3, 10):
        from truststore import SSLContext

        context = SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    else:
        context = ssl.create_default_context()
    if ca_bundle := os.environ.get("FLPA_CA_BUNDLE"):
        context.load_verify_locations(cafile=ca_bundle)
    return context
