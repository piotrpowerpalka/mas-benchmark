import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric import rsa

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import gen_compose
import prepare_test_environment


class TestEnvironmentSecurityTests(unittest.TestCase):
    def test_generates_unique_credentials_and_trusted_prosody_certificate(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            prepare_test_environment.prepare_test_environment(output, "prosody")

            environment = dict(
                line.split("=", 1)
                for line in (output / ".env").read_text(encoding="utf-8").splitlines()
            )
            certificates = output / "prosody" / "certs"
            ca = x509.load_pem_x509_certificate((certificates / "ca.crt").read_bytes())
            server = x509.load_pem_x509_certificate(
                (certificates / "localhost.crt").read_bytes()
            )
            private_key = serialization.load_pem_private_key(
                (certificates / "localhost.key").read_bytes(),
                password=None,
            )
            if os.name != "nt":
                self.assertEqual(
                    (certificates / "localhost.key").stat().st_mode & 0o777,
                    0o600,
                )
                self.assertEqual((output / ".env").stat().st_mode & 0o777, 0o600)

        self.assertEqual(
            set(environment),
            {
                "SPADE_AGENT_PASSWORD",
                "TIGASE_ADMIN_PASSWORD",
                "TIGASE_DB_PASSWORD",
            },
        )
        self.assertEqual(len(set(environment.values())), 3)
        self.assertTrue(all(len(password) >= 40 for password in environment.values()))
        self.assertEqual(server.issuer, ca.subject)
        self.assertEqual(
            server.public_key().public_numbers(),
            private_key.public_key().public_numbers(),
        )
        self.assertEqual(
            set(
                server.extensions.get_extension_for_class(
                    x509.SubjectAlternativeName
                ).value.get_values_for_type(x509.DNSName)
            ),
            {"localhost", "serverhello"},
        )
        ca.public_key().verify(
            server.signature,
            server.tbs_certificate_bytes,
            padding.PKCS1v15(),
            server.signature_hash_algorithm,
        )

    def test_certificate_generation_supports_required_backend_argument(self):
        generate_key = rsa.generate_private_key
        sign = x509.CertificateBuilder.sign

        def legacy_generate_key(public_exponent, key_size, backend):
            return generate_key(public_exponent, key_size, backend=backend)

        def legacy_sign(builder, private_key, algorithm, backend):
            return sign(builder, private_key, algorithm, backend=backend)

        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(rsa, "generate_private_key", legacy_generate_key):
                with mock.patch.object(x509.CertificateBuilder, "sign", legacy_sign):
                    prepare_test_environment.prepare_test_environment(directory, "prosody")
            self.assertTrue((Path(directory) / "prosody" / "certs" / "ca.crt").is_file())

    def test_renders_tigase_admin_password_only_in_run_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            config = output / "tigase" / "config" / "config.tdsl"
            config.parent.mkdir(parents=True)
            config.write_text(
                "'admin-password' = "
                + prepare_test_environment.TIGASE_PASSWORD_MARKER
                + "\n",
                encoding="utf-8",
            )

            prepare_test_environment.prepare_test_environment(output, "tigase")

            rendered = config.read_text(encoding="utf-8")
            environment = dict(
                line.split("=", 1)
                for line in (output / ".env").read_text(encoding="utf-8").splitlines()
            )
            if os.name != "nt":
                self.assertEqual(config.stat().st_mode & 0o777, 0o600)

        self.assertNotIn(prepare_test_environment.TIGASE_PASSWORD_MARKER, rendered)
        self.assertTrue(
            any(
                line == "'admin-password' = " + environment["TIGASE_ADMIN_PASSWORD"]
                for line in rendered.splitlines()
            )
        )
    def test_compose_requires_generated_credentials_and_only_bypasses_tigase_tls(self):
        prosody = gen_compose.gen_compose("prosody", 3, 10, 1, 10, "inform", 1)
        tigase = gen_compose.gen_compose("tigase", 3, 10, 1, 10, "inform", 1)

        for compose in (prosody, tigase):
            self.assertIn(
                "SPADE_AGENT_PASSWORD: ${SPADE_AGENT_PASSWORD:?Generate_test_environment_first}",
                compose,
            )
            self.assertNotIn("--password", compose)
        self.assertNotIn("--insecure-tls", prosody)
        self.assertIn("--insecure-tls", tigase)
        self.assertIn(
            "DB_ROOT_PASS=${TIGASE_DB_PASSWORD:?Generate_test_environment_first}",
            tigase,
        )


if __name__ == "__main__":
    unittest.main()
