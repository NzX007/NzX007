from __future__ import annotations

import base64
import logging
import os
from datetime import datetime, timezone
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.serialization import pkcs12

logger = logging.getLogger(__name__)

_FERNET: Fernet | None = None


SENSITIVE_KEYS = {
    "senha",
    "password",
    "senha_municipal",
    "certificate_password",
    "a1_cert_password",
    "token",
    "secret",
    "api_key",
}


def _get_or_create_fernet() -> Fernet:
    global _FERNET
    if _FERNET:
        return _FERNET

    env_key = os.getenv("CERT_ENCRYPTION_KEY")
    if env_key:
        _FERNET = Fernet(env_key.encode("utf-8"))
        return _FERNET

    generated = Fernet.generate_key()
    logger.warning(
        "CERT_ENCRYPTION_KEY não definido. Gerando chave efêmera (apenas ambiente atual)."
    )
    _FERNET = Fernet(generated)
    return _FERNET


def encrypt_text(value: str) -> str:
    return _get_or_create_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_text(value: str) -> str:
    return _get_or_create_fernet().decrypt(value.encode("utf-8")).decode("utf-8")


def encrypt_bytes(data: bytes) -> str:
    encrypted = _get_or_create_fernet().encrypt(data)
    return base64.b64encode(encrypted).decode("utf-8")


def decrypt_bytes(encoded: str) -> bytes:
    encrypted = base64.b64decode(encoded.encode("utf-8"))
    return _get_or_create_fernet().decrypt(encrypted)


def mask_secret(value: str | None) -> str:
    if not value:
        return ""
    if len(value) < 4:
        return "***"
    return f"{value[:2]}***{value[-1]}"


def redact_payload(payload: dict[str, Any]) -> dict[str, Any]:
    def _walk(value: Any, key: str | None = None) -> Any:
        if isinstance(value, dict):
            return {k: _walk(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [_walk(item, key) for item in value]
        if key and key.lower() in SENSITIVE_KEYS:
            return "***redacted***"
        return value

    return _walk(payload)


def validate_a1_certificate(cert_bytes: bytes, cert_password: str) -> dict[str, Any]:
    try:
        private_key, cert, additional = pkcs12.load_key_and_certificates(
            cert_bytes, cert_password.encode("utf-8")
        )
        if private_key is None or cert is None:
            return {
                "ok": False,
                "status": "FAIL",
                "message": "PKCS12 inválido: certificado/chave privada ausentes.",
            }

        return {
            "ok": True,
            "status": "PASS",
            "message": "Certificado A1 válido.",
            "details": {
                "subject": cert.subject.rfc4514_string(),
                "issuer": cert.issuer.rfc4514_string(),
                "not_valid_before": cert.not_valid_before_utc.isoformat(),
                "not_valid_after": cert.not_valid_after_utc.isoformat(),
                "chain_certificates": len(additional or []),
            },
        }
    except (ValueError, InvalidToken) as exc:
        return {
            "ok": False,
            "status": "FAIL",
            "message": f"Falha ao validar certificado A1: {exc}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "status": "FAIL",
            "message": f"Erro inesperado na validação de certificado: {exc}",
        }


def serialize_doc(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    if isinstance(value, list):
        return [serialize_doc(v) for v in value]
    if isinstance(value, dict):
        return {k: serialize_doc(v) for k, v in value.items() if k != "_id"}
    return value
