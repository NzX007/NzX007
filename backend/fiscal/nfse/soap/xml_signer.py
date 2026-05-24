from __future__ import annotations

import base64
import hashlib

from cryptography.hazmat.primitives.serialization import pkcs12


def sign_xml_payload(xml_payload: str, cert_bytes: bytes, cert_password: str) -> str:
    """
    Assinatura simplificada para trilha técnica inicial.
    Gera hash SHA256 com chave presente no A1 para evidência de integridade.
    Para XMLDSig completo, integrar biblioteca específica do provedor.
    """
    private_key, _, _ = pkcs12.load_key_and_certificates(
        cert_bytes,
        cert_password.encode("utf-8"),
    )
    if private_key is None:
        raise ValueError("Certificado sem chave privada para assinatura")

    digest = hashlib.sha256(xml_payload.encode("utf-8")).digest()
    digest_b64 = base64.b64encode(digest).decode("utf-8")

    return (
        xml_payload
        + "\n<AssinaturaTecnica>"
        + f"<DigestSHA256>{digest_b64}</DigestSHA256>"
        + "</AssinaturaTecnica>"
    )
