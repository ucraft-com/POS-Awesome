import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import quote

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from posawesome.posawesome.settings import terminal


class TestTerminal(unittest.TestCase):
    def setUp(self):
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Test")])
        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .serial_number(1)
            .not_valid_before(now)
            .not_valid_after(now + timedelta(hours=1))
            .public_key(key.public_key())
            .sign(key, hashes.SHA256())
        )
        self.pem = cert.public_bytes(serialization.Encoding.PEM).decode()
        self.direct = {"SSL_CLIENT_VERIFY": "SUCCESS", "SSL_CLIENT_CERT": self.pem}

    def test_only_verified_certificate(self):
        secret = "x" * 32
        headers = {
            "HTTP_X_POSA_CLIENT_VERIFY": "SUCCESS",
            "HTTP_X_POSA_CLIENT_CERT": quote(self.pem),
            "HTTP_X_POSA_PROXY_TOKEN": secret,
        }
        fingerprint = terminal.client_key(self.direct)
        self.assertEqual(len(fingerprint), 64)
        self.assertEqual(fingerprint, terminal.client_key(headers, secret))
        for token in (None, "", "z" * 32):
            self.assertIsNone(terminal.client_key(headers, token))
        self.assertIsNone(terminal.client_key(dict(headers, HTTP_X_POSA_CLIENT_VERIFY="FAILED"), secret))
        self.assertIsNone(terminal.client_key(dict(self.direct, SSL_CLIENT_CERT="malformed")))
        self.assertIsNone(terminal.client_key(dict(self.direct, SSL_CLIENT_VERIFY="NONE")))

    @patch.object(terminal, "frappe")
    def test_binding_is_scoped_and_cashier_cannot_configure(self, api):
        api.local.request.environ = self.direct
        api.local.site = "site"
        profile = SimpleNamespace(name="A", company="AC")
        first = terminal.binding_for(profile)
        profile.name = "B"
        self.assertNotEqual(first, terminal.binding_for(profile))
        profile.name = "A"
        profile.company = "BC"
        self.assertNotEqual(first, terminal.binding_for(profile))
        api.session.user = "Cashier"
        api.get_roles.return_value = ["POS User"]
        self.assertIsNone(terminal.terminal_context(profile))
