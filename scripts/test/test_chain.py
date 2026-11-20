"""Chain validation regression tests for verify_authenticode.check_chain.

Run: uv run --no-project --python 3.12 --with asn1crypto==1.5.1 \
       --with cryptography==46.0.3 python -I scripts/test/test_chain.py
"""

from __future__ import annotations

import datetime
import sys
from pathlib import Path

from asn1crypto import cms, x509 as ax509
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import verify_authenticode as va  # noqa: E402

NOW = datetime.datetime.now(datetime.timezone.utc)


def name(org: str) -> x509.Name:
    return x509.Name(
        [
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, org),
            x509.NameAttribute(NameOID.COMMON_NAME, org),
        ]
    )


def make(
    subject: str,
    issuer: tuple[x509.Name, ec.EllipticCurvePrivateKey] | None,
    ca: bool,
    code_signing: bool,
) -> tuple[x509.Certificate, ec.EllipticCurvePrivateKey]:
    key = ec.generate_private_key(ec.SECP256R1())
    issuer_name, issuer_key = issuer if issuer else (name(subject), key)
    builder = (
        x509.CertificateBuilder()
        .subject_name(name(subject))
        .issuer_name(issuer_name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(NOW)
        .not_valid_after(NOW + datetime.timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
    )
    if code_signing:
        builder = builder.add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CODE_SIGNING]), critical=False
        )
    return builder.sign(issuer_key, hashes.SHA256()), key


def der(cert: x509.Certificate) -> bytes:
    return cert.public_bytes(serialization.Encoding.DER)


def run(
    leaf: x509.Certificate, pool: list[x509.Certificate], root: x509.Certificate
) -> bool:
    signed = cms.SignedData(
        {"certificates": [ax509.Certificate.load(der(c)) for c in pool]}
    )
    try:
        va.check_chain(signed, ax509.Certificate.load(der(leaf)), der(root))
    except (va.VerificationError, ValueError) as exc:
        print(f"    rejected: {exc}")
        return False
    return True


def main() -> int:
    root, root_key = make("Test Root", None, ca=True, code_signing=False)
    inter, inter_key = make(
        "Test CA", (root.subject, root_key), ca=True, code_signing=False
    )
    good, _ = make(
        "Mistral AI SAS", (inter.subject, inter_key), ca=False, code_signing=True
    )
    rogue, rogue_key = make(
        "Someone", (inter.subject, inter_key), ca=False, code_signing=True
    )
    forged, _ = make(
        "Mistral AI SAS", (rogue.subject, rogue_key), ca=False, code_signing=True
    )
    no_eku, _ = make(
        "Mistral AI SAS", (inter.subject, inter_key), ca=False, code_signing=False
    )
    cases = [
        ("legitimate chain accepted", run(good, [good, inter], root), True),
        (
            "end-entity used as CA rejected",
            run(forged, [forged, rogue, inter], root),
            False,
        ),
        (
            "leaf without code-signing EKU rejected",
            run(no_eku, [no_eku, inter], root),
            False,
        ),
    ]
    failed = 0
    for label, got, want in cases:
        print(f"{'✓' if got == want else '✕'} {label}")
        failed += got != want
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
