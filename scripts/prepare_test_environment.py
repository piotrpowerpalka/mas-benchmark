#!/usr/bin/env python3
"""Generate run-local credentials and TLS material for SPADE test deployments."""

import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import secrets

from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


TIGASE_PASSWORD_MARKER = "__TIGASE_ADMIN_PASSWORD__"


def _write_restricted(path, content, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(
        str(path),
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        mode,
    )
    with os.fdopen(descriptor, "wb") as output:
        output.write(content)
    if os.name != "nt":
        os.chmod(str(path), mode)


def _generate_prosody_certificates(certificate_directory):
    certificate_directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    backend = default_backend()
    ca_subject = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "MAS-Benchmark local test CA")]
    )
    ca_key = rsa.generate_private_key(
        public_exponent=65537, key_size=2048, backend=backend
    )
    ca_certificate = (
        x509.CertificateBuilder()
        .subject_name(ca_subject)
        .issuer_name(ca_subject)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=None,
                decipher_only=None,
            ),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256(), backend)
    )

    server_key = rsa.generate_private_key(
        public_exponent=65537, key_size=2048, backend=backend
    )
    server_subject = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "serverhello")]
    )
    server_certificate = (
        x509.CertificateBuilder()
        .subject_name(server_subject)
        .issuer_name(ca_subject)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("localhost"), x509.DNSName("serverhello")]
            ),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256(), backend)
    )

    _write_restricted(
        certificate_directory / "ca.crt",
        ca_certificate.public_bytes(serialization.Encoding.PEM),
        0o644,
    )
    _write_restricted(
        certificate_directory / "localhost.crt",
        server_certificate.public_bytes(serialization.Encoding.PEM),
        0o644,
    )
    _write_restricted(
        certificate_directory / "localhost.key",
        server_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
        0o600,
    )


def prepare_test_environment(output_directory, platform):
    """Create isolated credentials and certificates in one experiment directory."""
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)

    tigase_config = output_directory / "tigase" / "config" / "config.tdsl"
    tigase_config_text = None
    if platform == "tigase":
        tigase_config_text = tigase_config.read_text(encoding="utf-8")
        if tigase_config_text.count(TIGASE_PASSWORD_MARKER) != 1:
            raise ValueError(
                "Expected one Tigase admin-password marker in config.tdsl"
            )

    credentials = {
        "SPADE_AGENT_PASSWORD": secrets.token_urlsafe(32),
        "TIGASE_ADMIN_PASSWORD": secrets.token_urlsafe(32),
        "TIGASE_DB_PASSWORD": secrets.token_urlsafe(32),
    }
    env_content = "".join(
        "{}={}\n".format(name, value) for name, value in credentials.items()
    ).encode("utf-8")
    _write_restricted(output_directory / ".env", env_content, 0o600)

    _generate_prosody_certificates(output_directory / "prosody" / "certs")
    if tigase_config_text is not None:
        rendered_config = tigase_config_text.replace(
            TIGASE_PASSWORD_MARKER, credentials["TIGASE_ADMIN_PASSWORD"]
        )
        _write_restricted(
            tigase_config,
            rendered_config.encode("utf-8"),
            0o600,
        )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate per-run credentials and test TLS certificates."
    )
    parser.add_argument("output_directory", type=Path)
    parser.add_argument("platform", choices=("prosody", "tigase"))
    args = parser.parse_args(argv)
    prepare_test_environment(args.output_directory, args.platform)


if __name__ == "__main__":
    main()
