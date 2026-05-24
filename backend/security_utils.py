from __future__ import annotations

import base64
import hashlib
import logging
import os
from datetime import datetime, timezone
from typing import Any

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import pkcs12

logger = logging.getLogger(__name__)

_AES_KEY: bytes | None = None
_LEGACY_FERNET: Fernet | None = None

SENSITIVE_KEYS = {
    "senha",
    "password",
    "senha_municipal",
    "certificate_password",
    "a1_cert_password",
    "token",
    "secret",
    "api_key",
    "encrypted_password",
}


def _get_aes_key() -> bytes:
    global _AES_KEY
    if _AES_KEY:
        return _AES_KEY

    key_str = os.getenv("NFSE_CREDENTIALS_ENCRYPTION_KEY") or os.getenv("CERT_ENCRYPTION_KEY")
    if key_str:
        try:
            raw = base64.urlsafe_b64decode(key_str.encode("utf-8"))
            if len(raw) == 32:
                _AES_KEY = raw
                return _AES_KEY
        except Exception:
            if len(key_str.encode("utf-8")) == 32:
                _AES_KEY = key_str.encode("utf-8")
                return _AES_KEY

    fallback_seed = f"{os.getenv('MONGO_URL', 'dev')}|{os.getenv('DB_NAME', 'app')}".encode("utf-8")
    generated = hashlib.sha256(fallback_seed).digest()
    logger.warning(
        "NFSE_CREDENTIALS_ENCRYPTION_KEY não configurada. Usando chave AES-256 derivada do ambiente (defina chave explícita em produção)."
    )
    _AES_KEY = generated
    return _AES_KEY


def _get_legacy_fernet() -> Fernet | None:
    global _LEGACY_FERNET
    if _LEGACY_FERNET:
        return _LEGACY_FERNET

    key_str = os.getenv("CERT_ENCRYPTION_KEY")
    if not key_str:
        return None

    try:
        _LEGACY_FERNET = Fernet(key_str.encode("utf-8"))
        return _LEGACY_FERNET
    except Exception:
        return None


def encrypt_text(value: str) -> str:
    key = _get_aes_key()
    aes = AESGCM(key)
    nonce = os.urandom(12)
    encrypted = aes.encrypt(nonce, value.encode("utf-8"), None)
    payload = base64.urlsafe_b64encode(nonce + encrypted).decode("utf-8")
    return f"v2:{payload}"


def decrypt_text(value: str) -> str:
    if value.startswith("v2:"):
        raw = base64.urlsafe_b64decode(value.split("v2:", 1)[1].encode("utf-8"))
        nonce = raw[:12]
        ciphertext = raw[12:]
        aes = AESGCM(_get_aes_key())
        return aes.decrypt(nonce, ciphertext, None).decode("utf-8")

    legacy = _get_legacy_fernet()
    if legacy:
        return legacy.decrypt(value.encode("utf-8")).decode("utf-8")

    raise ValueError("Formato de segredo não suportado.")


def encrypt_bytes(data: bytes) -> str:
    key = _get_aes_key()
    aes = AESGCM(key)
    nonce = os.urandom(12)
    encrypted = aes.encrypt(nonce, data, None)
    payload = base64.urlsafe_b64encode(nonce + encrypted).decode("utf-8")
    return f"v2:{payload}"


def decrypt_bytes(encoded: str) -> bytes:
    if encoded.startswith("v2:"):
        raw = base64.urlsafe_b64decode(encoded.split("v2:", 1)[1].encode("utf-8"))
        nonce = raw[:12]
        ciphertext = raw[12:]
        return AESGCM(_get_aes_key()).decrypt(nonce, ciphertext, None)

    legacy = _get_legacy_fernet()
    if legacy:
        return legacy.decrypt(base64.b64decode(encoded.encode("utf-8")))

    raise ValueError("Formato de conteúdo criptografado não suportado.")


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
    except Exception as exc:
        return {
            "ok": False,
            "status": "FAIL",
            "message": f"Falha ao validar certificado A1: {exc}",
        }


def serialize_doc(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    if isinstance(value, list):
        return [serialize_doc(v) for v in value]
    if isinstance(value, dict):
        return {k: serialize_doc(v) for k, v in value.items() if k != "_id"}
    return value
