"""Verify the Authenticode signature of a Windows installer, offline.

Checks, in order:
  1. the PE image digest recomputed from the file matches the signed digest;
  2. the CMS signature over the signed attributes is valid for the signer key;
  3. the signer certificate chains up to the pinned root certificate;
  4. the signer subject organisation is the expected publisher.

Exit code 0 only when every check passes. Prints the signer on success.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from collections.abc import Callable
from pathlib import Path

from asn1crypto import cms, core, x509
from cryptography import x509 as cx509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

HASHES = {
    "sha1": hashlib.sha1,
    "sha256": hashlib.sha256,
    "sha384": hashlib.sha384,
    "sha512": hashlib.sha512,
}
CRYPTO_HASHES: dict[str, Callable[[], hashes.HashAlgorithm]] = {
    "sha1": hashes.SHA1,
    "sha256": hashes.SHA256,
    "sha384": hashes.SHA384,
    "sha512": hashes.SHA512,
}


class VerificationError(Exception):
    """Raised when one verification step fails."""


class SpcAttributeTypeAndOptionalValue(core.Sequence):  # type: ignore[misc]  # asn1crypto ships no type stubs
    _fields = [("type", core.ObjectIdentifier), ("value", core.Any, {"optional": True})]


class DigestInfo(core.Sequence):  # type: ignore[misc]  # asn1crypto ships no type stubs
    _fields = [("digest_algorithm", cms.DigestAlgorithm), ("digest", core.OctetString)]


class SpcIndirectDataContent(core.Sequence):  # type: ignore[misc]  # asn1crypto ships no type stubs
    _fields = [
        ("data", SpcAttributeTypeAndOptionalValue),
        ("message_digest", DigestInfo),
    ]


def pe_layout(data: bytes) -> tuple[int, int, int, int]:
    """Return (checksum offset, security dir entry offset, cert table offset, cert table size)."""
    if data[:2] != b"MZ":
        raise VerificationError("not a PE file")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe : pe + 4] != b"PE\0\0":
        raise VerificationError("invalid PE signature")
    opt = pe + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    if magic not in (0x10B, 0x20B):
        raise VerificationError("unknown optional header")
    datadir = opt + (96 if magic == 0x10B else 112)
    secdir = datadir + 4 * 8
    cert_off, cert_size = struct.unpack_from("<II", data, secdir)
    if cert_off == 0 or cert_size == 0 or cert_off + cert_size > len(data):
        raise VerificationError("file is not signed")
    return opt + 64, secdir, cert_off, cert_size


def pe_digest(data: bytes, algo: str) -> bytes:
    """Authenticode image digest: skips checksum, security entry and the certificate table."""
    checksum, secdir, cert_off, cert_size = pe_layout(data)
    h = HASHES[algo]()
    h.update(data[:checksum])
    h.update(data[checksum + 4 : secdir])
    h.update(data[secdir + 8 : cert_off])
    h.update(data[cert_off + cert_size :])
    return h.digest()


def load_signed_data(data: bytes) -> cms.SignedData:
    _, _, cert_off, cert_size = pe_layout(data)
    length, _revision, cert_type = struct.unpack_from("<IHH", data, cert_off)
    if cert_type != 2:
        raise VerificationError("certificate table is not PKCS#7")
    info = cms.ContentInfo.load(data[cert_off + 8 : cert_off + length])
    if info["content_type"].native != "signed_data":
        raise VerificationError("signature is not SignedData")
    return info["content"]


def check_image_digest(data: bytes, signed: cms.SignedData) -> bytes:
    """Compare the recomputed image digest with the signed one; return the signed content bytes."""
    content = signed["encap_content_info"]["content"]
    spc = content.parse(SpcIndirectDataContent)
    algo = spc["message_digest"]["digest_algorithm"]["algorithm"].native
    if algo not in HASHES or algo == "sha1":
        raise VerificationError(f"unsupported image digest algorithm: {algo}")
    if spc["message_digest"]["digest"].native != pe_digest(data, algo):
        raise VerificationError("file content does not match its signature")
    # Authenticode hashes the SpcIndirectDataContent value without its tag and length,
    # once the explicit [0] wrapper of the encapsulated content is removed.
    return strip_tlv_header(strip_tlv_header(content.dump()))


def strip_tlv_header(der: bytes) -> bytes:
    """Return the value octets of a single DER TLV element (short or long length form)."""
    if len(der) < 2:
        raise VerificationError("truncated ASN.1 element")
    first = der[1]
    if first < 0x80:
        start, length = 2, first
    else:
        count = first & 0x7F
        start, length = 2 + count, int.from_bytes(der[2 : 2 + count], "big")
    if start + length != len(der):
        raise VerificationError("unexpected ASN.1 length")
    return der[start:]


def find_signer_cert(
    signed: cms.SignedData, signer: cms.SignerInfo
) -> x509.Certificate:
    sid = signer["sid"]
    if sid.name != "issuer_and_serial_number":
        raise VerificationError("unsupported signer identifier")
    wanted = sid.chosen
    for choice in signed["certificates"]:
        cert = choice.chosen
        if (
            cert.issuer == wanted["issuer"]
            and cert.serial_number == wanted["serial_number"].native
        ):
            return cert
    raise VerificationError("signer certificate not found")


def check_cms_signature(signed: cms.SignedData, content: bytes) -> x509.Certificate:
    signer = signed["signer_infos"][0]
    algo = signer["digest_algorithm"]["algorithm"].native
    attrs = signer["signed_attrs"]
    digest = next(
        a["values"][0].native for a in attrs if a["type"].native == "message_digest"
    )
    if digest != HASHES[algo](content).digest():
        raise VerificationError("signed attributes do not match the signed content")
    cert = find_signer_cert(signed, signer)
    signed_bytes = attrs.untag().dump(force=True)
    verify_raw(cert.dump(), signer["signature"].native, signed_bytes, algo)
    return cert


def verify_raw(cert_der: bytes, signature: bytes, payload: bytes, algo: str) -> None:
    key = cx509.load_der_x509_certificate(cert_der).public_key()
    try:
        if isinstance(key, rsa.RSAPublicKey):
            key.verify(signature, payload, padding.PKCS1v15(), CRYPTO_HASHES[algo]())
        elif isinstance(key, ec.EllipticCurvePublicKey):
            key.verify(signature, payload, ec.ECDSA(CRYPTO_HASHES[algo]()))
        else:
            raise VerificationError("unsupported signer key type")
    except InvalidSignature as exc:
        raise VerificationError("invalid signature") from exc


def check_chain(
    signed: cms.SignedData, leaf: x509.Certificate, root_der: bytes
) -> None:
    """Walk issuer links from the leaf up to the pinned root.

    Every link checks the issuer signature, and every issuer must be a real CA
    (basicConstraints CA=true, keyCertSign, path length respected). The leaf must
    be a code-signing end-entity certificate. Validity periods are not checked:
    code-signing leaves are short-lived and rely on a countersigned timestamp.
    """
    pool = [
        cx509.load_der_x509_certificate(c.chosen.dump()) for c in signed["certificates"]
    ]
    root = cx509.load_der_x509_certificate(root_der)
    current = cx509.load_der_x509_certificate(leaf.dump())
    check_leaf(current)
    seen = {current.fingerprint(hashes.SHA256())}
    for depth in range(8):
        if current.issuer == root.subject:
            check_issuer(root, depth)
            current.verify_directly_issued_by(root)
            return
        parent = next((c for c in pool if c.subject == current.issuer), None)
        if parent is None:
            raise VerificationError("certificate chain does not reach the trusted root")
        fingerprint = parent.fingerprint(hashes.SHA256())
        if fingerprint in seen:
            raise VerificationError("certificate chain contains a loop")
        seen.add(fingerprint)
        check_issuer(parent, depth)
        current.verify_directly_issued_by(parent)
        current = parent
    raise VerificationError("certificate chain too long")


def extension_value(cert: cx509.Certificate, oid: cx509.ObjectIdentifier) -> object:
    try:
        return cert.extensions.get_extension_for_oid(oid).value
    except cx509.ExtensionNotFound:
        return None


def check_leaf(cert: cx509.Certificate) -> None:
    usage = extension_value(cert, cx509.oid.ExtensionOID.EXTENDED_KEY_USAGE)
    if not isinstance(usage, cx509.ExtendedKeyUsage) or (
        cx509.oid.ExtendedKeyUsageOID.CODE_SIGNING not in usage
    ):
        raise VerificationError("signer certificate is not a code-signing certificate")
    constraints = extension_value(cert, cx509.oid.ExtensionOID.BASIC_CONSTRAINTS)
    if isinstance(constraints, cx509.BasicConstraints) and constraints.ca:
        raise VerificationError("signer certificate must not be a CA")


def check_issuer(cert: cx509.Certificate, intermediates_below: int) -> None:
    """Require a CA certificate allowed to sign certificates at this depth."""
    constraints = extension_value(cert, cx509.oid.ExtensionOID.BASIC_CONSTRAINTS)
    if not isinstance(constraints, cx509.BasicConstraints) or not constraints.ca:
        raise VerificationError(f"issuer {cert.subject.rfc4514_string()} is not a CA")
    limit = constraints.path_length
    if limit is not None and intermediates_below > limit:
        raise VerificationError("certificate path length constraint exceeded")
    usage = extension_value(cert, cx509.oid.ExtensionOID.KEY_USAGE)
    if isinstance(usage, cx509.KeyUsage) and not usage.key_cert_sign:
        raise VerificationError("issuer is not allowed to sign certificates")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path)
    parser.add_argument(
        "--root", type=Path, required=True, help="pinned root certificate (DER)"
    )
    parser.add_argument(
        "--organization", required=True, help="expected signer organisation (O=)"
    )
    args = parser.parse_args()
    data = args.file.read_bytes()
    try:
        signed = load_signed_data(data)
        content = check_image_digest(data, signed)
        leaf = check_cms_signature(signed, content)
        check_chain(signed, leaf, args.root.read_bytes())
    except (VerificationError, ValueError, InvalidSignature) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    org = leaf.subject.native.get("organization_name")
    if org != args.organization:
        print(
            f"FAIL: signed by {org!r}, expected {args.organization!r}", file=sys.stderr
        )
        return 1
    print(f"OK: {leaf.subject.human_friendly}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
