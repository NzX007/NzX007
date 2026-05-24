from __future__ import annotations

import asyncio
import os
from typing import Any

import requests

from security_utils import validate_a1_certificate

REQUEST_TIMEOUT = 15


async def test_petrolina_connection(
    login_municipal: str | None,
    senha_municipal: str | None,
    login_endpoint: str | None,
) -> dict[str, Any]:
    def _run() -> dict[str, Any]:
        base_url = os.getenv("PETROLINA_BASE_URL", "https://petrolina.pe.gov.br/nfs/")

        try:
            resp = requests.get(base_url, timeout=REQUEST_TIMEOUT)
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "message": f"Falha de conectividade com portal Petrolina: {exc}",
                "details": {"base_url": base_url},
            }

        if not (login_municipal and senha_municipal):
            return {
                "ok": True,
                "status": "BLOCKED",
                "message": "Portal acessível, mas credenciais municipais não configuradas.",
                "details": {
                    "http_status": resp.status_code,
                    "next_steps": [
                        "Configurar login municipal",
                        "Configurar senha municipal",
                    ],
                },
            }

        if not login_endpoint:
            return {
                "ok": True,
                "status": "PASS",
                "message": (
                    "Conectividade com Petrolina validada. Endpoint de login não informado; "
                    "teste transacional de credenciais não executado."
                ),
                "details": {
                    "http_status": resp.status_code,
                    "next_steps": [
                        "Opcional: configurar PETROLINA_LOGIN_ENDPOINT para teste de login transacional"
                    ],
                },
            }

        try:
            auth_resp = requests.post(
                login_endpoint,
                data={"login": login_municipal, "senha": senha_municipal},
                timeout=REQUEST_TIMEOUT,
            )
            ok = auth_resp.status_code in (200, 302)
            return {
                "ok": ok,
                "status": "PASS" if ok else "FAIL",
                "message": f"Teste de login Petrolina executado (HTTP {auth_resp.status_code}).",
                "details": {"http_status": auth_resp.status_code},
            }
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "message": f"Erro ao testar login municipal em Petrolina: {exc}",
                "details": {"login_endpoint": login_endpoint},
            }

    return await asyncio.to_thread(_run)


async def test_juazeiro_certificate(
    cert_bytes: bytes | None,
    cert_password: str | None,
) -> dict[str, Any]:
    if not cert_bytes or not cert_password:
        return {
            "ok": False,
            "status": "BLOCKED",
            "message": "Certificado A1 ou senha não informado para Juazeiro.",
            "details": {
                "next_steps": ["Fazer upload do certificado A1", "Informar senha do certificado"]
            },
        }

    return validate_a1_certificate(cert_bytes, cert_password)


async def test_juazeiro_webiss_login(
    login_municipal: str | None,
    senha_municipal: str | None,
) -> dict[str, Any]:
    def _run() -> dict[str, Any]:
        wsdl_url = os.getenv(
            "JUAZEIRO_WEBISS_WSDL", "https://homologacao.webiss.com.br/ws/nfse.asmx?WSDL"
        )

        try:
            resp = requests.get(wsdl_url, timeout=REQUEST_TIMEOUT)
            wsdl_text = resp.text.lower()
            has_gerar_nfse = "gerarnfse" in wsdl_text
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "message": f"Falha ao acessar WSDL WebISS: {exc}",
                "details": {"wsdl_url": wsdl_url},
            }

        if not (login_municipal and senha_municipal):
            return {
                "ok": resp.status_code == 200,
                "status": "BLOCKED",
                "message": "WSDL acessível, porém credenciais de login WebISS não configuradas.",
                "details": {"wsdl_status": resp.status_code, "has_gerarnfse": has_gerar_nfse},
            }

        return {
            "ok": resp.status_code == 200,
            "status": "PASS" if resp.status_code == 200 else "FAIL",
            "message": (
                "Pré-validação WebISS executada (conectividade + credenciais presentes). "
                "Login transacional depende de operação SOAP municipal específica."
            ),
            "details": {
                "wsdl_status": resp.status_code,
                "has_gerarnfse": has_gerar_nfse,
            },
        }

    return await asyncio.to_thread(_run)


async def test_juazeiro_homolog_issue(
    cert_bytes: bytes | None,
    cert_password: str | None,
    login_municipal: str | None,
    senha_municipal: str | None,
) -> dict[str, Any]:
    wsdl_url = os.getenv(
        "JUAZEIRO_WEBISS_WSDL", "https://homologacao.webiss.com.br/ws/nfse.asmx?WSDL"
    )

    def _run() -> dict[str, Any]:
        try:
            resp = requests.get(wsdl_url, timeout=REQUEST_TIMEOUT)
            has_gerar_nfse = "gerarnfse" in resp.text.lower()
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "message": f"Falha ao acessar WSDL WebISS: {exc}",
                "details": {"wsdl_url": wsdl_url},
            }

        missing = []
        if not cert_bytes:
            missing.append("certificado_a1")
        if not cert_password:
            missing.append("senha_certificado")
        if not login_municipal:
            missing.append("login_municipal")
        if not senha_municipal:
            missing.append("senha_municipal")

        if missing:
            return {
                "ok": False,
                "status": "BLOCKED",
                "message": "Emissão homologação bloqueada por credenciais ausentes.",
                "details": {"missing": missing, "has_gerarnfse": has_gerar_nfse},
            }

        cert_result = validate_a1_certificate(cert_bytes, cert_password)
        if not cert_result.get("ok"):
            return {
                "ok": False,
                "status": "FAIL",
                "message": cert_result.get("message", "Certificado inválido."),
                "details": cert_result.get("details", {}),
            }

        return {
            "ok": True,
            "status": "PASS",
            "message": (
                "Prontidão para emissão em homologação confirmada. "
                "Execução de emissão real depende de payload fiscal municipal completo."
            ),
            "details": {"wsdl_status": resp.status_code, "has_gerarnfse": has_gerar_nfse},
        }

    return await asyncio.to_thread(_run)


async def test_nacional_certificate(
    cert_bytes: bytes | None,
    cert_password: str | None,
    environment: str,
) -> dict[str, Any]:
    def _run() -> dict[str, Any]:
        docs_map = {
            "producao_restrita": os.getenv(
                "NACIONAL_DOCS_RESTRITA_URL", "https://sefin.producaorestrita.nfse.gov.br"
            ),
            "producao": os.getenv("NACIONAL_DOCS_PRODUCAO_URL", "https://sefin.nfse.gov.br"),
        }
        docs_url = docs_map.get(environment, docs_map["producao_restrita"])

        cert_check = None
        if cert_bytes and cert_password:
            cert_check = validate_a1_certificate(cert_bytes, cert_password)
            if not cert_check.get("ok"):
                return {
                    "ok": False,
                    "status": "FAIL",
                    "message": cert_check.get("message", "Certificado inválido."),
                    "details": cert_check.get("details", {}),
                }

        try:
            resp = requests.get(docs_url, timeout=REQUEST_TIMEOUT)
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "message": f"Falha de conectividade com Emissor Nacional: {exc}",
                "details": {"docs_url": docs_url},
            }

        if not (cert_bytes and cert_password):
            return {
                "ok": resp.status_code < 500,
                "status": "BLOCKED",
                "message": "Conectividade ok, mas certificado/senha não informados para autenticação real.",
                "details": {"http_status": resp.status_code, "docs_url": docs_url},
            }

        return {
            "ok": resp.status_code < 500,
            "status": "PASS" if resp.status_code < 500 else "FAIL",
            "message": "Teste de certificado no Emissor Nacional executado.",
            "details": {
                "http_status": resp.status_code,
                "docs_url": docs_url,
                "certificate": cert_check.get("details", {}) if cert_check else {},
            },
        }

    return await asyncio.to_thread(_run)


async def consult_nacional_municipal_params(city_code: str, environment: str) -> dict[str, Any]:
    def _run() -> dict[str, Any]:
        endpoint_env_var = (
            "NACIONAL_MUNICIPAL_PARAMS_ENDPOINT_RESTRITA"
            if environment == "producao_restrita"
            else "NACIONAL_MUNICIPAL_PARAMS_ENDPOINT_PRODUCAO"
        )
        endpoint_tpl = os.getenv(endpoint_env_var, "").strip()

        if not endpoint_tpl:
            return {
                "ok": False,
                "status": "BLOCKED",
                "message": (
                    f"Endpoint de parâmetros municipais não configurado ({endpoint_env_var})."
                ),
                "details": {
                    "next_steps": [
                        f"Configurar variável {endpoint_env_var} com URL oficial do provedor",
                        "Executar nova consulta com código IBGE válido",
                    ]
                },
            }

        url = endpoint_tpl.replace("{city_code}", city_code)

        try:
            resp = requests.get(url, timeout=REQUEST_TIMEOUT)
            preview = resp.text[:500]
            return {
                "ok": resp.status_code == 200,
                "status": "PASS" if resp.status_code == 200 else "FAIL",
                "message": f"Consulta de parâmetros municipais executada (HTTP {resp.status_code}).",
                "details": {
                    "url": url,
                    "http_status": resp.status_code,
                    "response_preview": preview,
                },
            }
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "message": f"Falha ao consultar parâmetros municipais: {exc}",
                "details": {"url": url},
            }

    return await asyncio.to_thread(_run)
