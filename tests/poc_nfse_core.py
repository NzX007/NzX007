#!/usr/bin/env python3
"""
POC Core NFS-e (Petrolina/PE, Juazeiro/BA WebISS, Emissor Nacional)
Sem mocks. Executa validações reais de conectividade/certificado e prontidão operacional.

Uso:
  python /app/tests/poc_nfse_core.py

Variáveis opcionais (.env ou ambiente):
  # Petrolina
  PETROLINA_BASE_URL=https://petrolina.pe.gov.br/nfs/
  PETROLINA_LOGIN=
  PETROLINA_PASSWORD=
  PETROLINA_LOGIN_ENDPOINT=

  # Juazeiro / WebISS
  JUAZEIRO_WEBISS_WSDL=https://homologacao.webiss.com.br/ws/nfse.asmx?WSDL
  JUAZEIRO_LOGIN=
  JUAZEIRO_PASSWORD=

  # Emissor Nacional
  NACIONAL_DOCS_URL=https://sefin.producaorestrita.nfse.gov.br/API/SefinNacional/docs/index.html
  NACIONAL_MUNICIPAL_PARAMS_ENDPOINT=
  NACIONAL_MUNICIPAL_CODE=2611101
  NACIONAL_ENV=producao_restrita

  # Certificado A1
  A1_CERT_PATH=
  A1_CERT_PASSWORD=
"""

from __future__ import annotations

import json
import os
import socket
import ssl
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from cryptography.hazmat.primitives.serialization import pkcs12
from dotenv import load_dotenv

REQUEST_TIMEOUT = 15


@dataclass
class TestResult:
    provider: str
    action: str
    ok: bool
    status: str  # PASS | FAIL | BLOCKED
    correlation_id: str
    details: str
    meta: dict[str, Any]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_correlation_id() -> str:
    return str(uuid.uuid4())


def mask_secret(value: str | None) -> str:
    if not value:
        return ""
    if len(value) <= 3:
        return "***"
    return value[:2] + "***" + value[-1]


def to_result(provider: str, action: str, ok: bool, status: str, details: str, **meta: Any) -> TestResult:
    return TestResult(
        provider=provider,
        action=action,
        ok=ok,
        status=status,
        correlation_id=new_correlation_id(),
        details=details,
        meta=meta,
    )


def http_get(url: str) -> requests.Response:
    return requests.get(url, timeout=REQUEST_TIMEOUT)


def test_petrolina_connection() -> TestResult:
    provider = "petrolina_pe"
    action = "testar_conexao"

    base_url = os.getenv("PETROLINA_BASE_URL", "https://petrolina.pe.gov.br/nfs/")
    login = os.getenv("PETROLINA_LOGIN", "")
    password = os.getenv("PETROLINA_PASSWORD", "")
    login_endpoint = os.getenv("PETROLINA_LOGIN_ENDPOINT", "")

    try:
        resp = http_get(base_url)
        reachable = resp.status_code < 500
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Portal indisponível: {exc}",
            base_url=base_url,
        )

    if not (login and password):
        return to_result(
            provider,
            action,
            ok=reachable,
            status="BLOCKED",
            details=(
                "Portal acessível, mas credenciais municipais ausentes para validar login real. "
                "Informe PETROLINA_LOGIN e PETROLINA_PASSWORD."
            ),
            http_status=resp.status_code,
            base_url=base_url,
        )

    if not login_endpoint:
        return to_result(
            provider,
            action,
            ok=reachable,
            status="BLOCKED",
            details=(
                "Credenciais informadas, porém endpoint de autenticação municipal não definido "
                "(PETROLINA_LOGIN_ENDPOINT)."
            ),
            http_status=resp.status_code,
            base_url=base_url,
            login=mask_secret(login),
        )

    try:
        auth_resp = requests.post(
            login_endpoint,
            data={"login": login, "senha": password},
            timeout=REQUEST_TIMEOUT,
        )
        ok = auth_resp.status_code in (200, 302)
        return to_result(
            provider,
            action,
            ok=ok,
            status="PASS" if ok else "FAIL",
            details=f"Teste de login executado com HTTP {auth_resp.status_code}.",
            login_endpoint=login_endpoint,
            login=mask_secret(login),
        )
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha no POST de login municipal: {exc}",
            login_endpoint=login_endpoint,
            login=mask_secret(login),
        )


def validate_a1_certificate() -> TestResult:
    provider = "shared"
    action = "testar_certificado_a1"

    cert_path = os.getenv("A1_CERT_PATH", "").strip()
    cert_password = os.getenv("A1_CERT_PASSWORD", "")

    if not cert_path or not cert_password:
        return to_result(
            provider,
            action,
            ok=False,
            status="BLOCKED",
            details="Certificado A1 não informado. Defina A1_CERT_PATH e A1_CERT_PASSWORD.",
        )

    p = Path(cert_path)
    if not p.exists() or not p.is_file():
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details="Arquivo de certificado não encontrado.",
            cert_path=str(p),
        )

    try:
        raw = p.read_bytes()
        private_key, cert, additional = pkcs12.load_key_and_certificates(raw, cert_password.encode("utf-8"))
        if private_key is None or cert is None:
            return to_result(
                provider,
                action,
                ok=False,
                status="FAIL",
                details="PKCS12 inválido: sem chave privada e/ou certificado.",
                cert_path=str(p),
            )

        not_valid_before = cert.not_valid_before_utc.isoformat()
        not_valid_after = cert.not_valid_after_utc.isoformat()

        return to_result(
            provider,
            action,
            ok=True,
            status="PASS",
            details="Certificado A1 carregado com sucesso.",
            cert_path=str(p),
            not_valid_before=not_valid_before,
            not_valid_after=not_valid_after,
            chain_certificates=len(additional or []),
        )
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha ao ler certificado A1: {exc}",
            cert_path=str(p),
        )


def test_juazeiro_webiss_login() -> TestResult:
    provider = "juazeiro_ba_webiss"
    action = "testar_login_webiss"

    wsdl_url = os.getenv("JUAZEIRO_WEBISS_WSDL", "https://homologacao.webiss.com.br/ws/nfse.asmx?WSDL")
    login = os.getenv("JUAZEIRO_LOGIN", "")
    password = os.getenv("JUAZEIRO_PASSWORD", "")

    try:
        wsdl_resp = http_get(wsdl_url)
        wsdl_text = wsdl_resp.text.lower()
        has_gerar_nfse = "gerarnfse" in wsdl_text
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha ao acessar WSDL WebISS: {exc}",
            wsdl_url=wsdl_url,
        )

    if not (login and password):
        return to_result(
            provider,
            action,
            ok=wsdl_resp.status_code == 200,
            status="BLOCKED",
            details=(
                "WSDL acessível, mas sem credenciais para validar login WebISS real. "
                "Informe JUAZEIRO_LOGIN e JUAZEIRO_PASSWORD."
            ),
            wsdl_url=wsdl_url,
            http_status=wsdl_resp.status_code,
            has_gerarnfse=has_gerar_nfse,
        )

    return to_result(
        provider,
        action,
        ok=wsdl_resp.status_code == 200,
        status="PASS" if wsdl_resp.status_code == 200 else "FAIL",
        details=(
            "Pré-validação WebISS concluída (conectividade + credenciais presentes). "
            "Login transacional depende de operação SOAP municipal específica."
        ),
        wsdl_url=wsdl_url,
        http_status=wsdl_resp.status_code,
        login=mask_secret(login),
        has_gerarnfse=has_gerar_nfse,
    )


def test_juazeiro_homolog_issue_readiness() -> TestResult:
    provider = "juazeiro_ba_webiss"
    action = "testar_emissao_homologacao"

    wsdl_url = os.getenv("JUAZEIRO_WEBISS_WSDL", "https://homologacao.webiss.com.br/ws/nfse.asmx?WSDL")
    cert_path = os.getenv("A1_CERT_PATH", "").strip()
    cert_password = os.getenv("A1_CERT_PASSWORD", "")
    login = os.getenv("JUAZEIRO_LOGIN", "")
    password = os.getenv("JUAZEIRO_PASSWORD", "")

    try:
        wsdl_resp = http_get(wsdl_url)
        wsdl_text = wsdl_resp.text.lower()
        has_gerar_nfse = "gerarnfse" in wsdl_text
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha ao consultar WSDL para emissão homologação: {exc}",
            wsdl_url=wsdl_url,
        )

    missing = []
    if not cert_path:
        missing.append("A1_CERT_PATH")
    if not cert_password:
        missing.append("A1_CERT_PASSWORD")
    if not login:
        missing.append("JUAZEIRO_LOGIN")
    if not password:
        missing.append("JUAZEIRO_PASSWORD")

    if missing:
        return to_result(
            provider,
            action,
            ok=False,
            status="BLOCKED",
            details=f"Faltam credenciais para emissão em homologação: {', '.join(missing)}",
            wsdl_url=wsdl_url,
            has_gerarnfse=has_gerar_nfse,
        )

    if not has_gerar_nfse:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details="WSDL não expõe operação GerarNfse esperada.",
            wsdl_url=wsdl_url,
        )

    return to_result(
        provider,
        action,
        ok=True,
        status="PASS",
        details=(
            "Pronto para testar emissão em homologação. "
            "Próximo passo: executar operação SOAP GerarNfse com payload ABRASF municipal."
        ),
        wsdl_url=wsdl_url,
        has_gerarnfse=has_gerar_nfse,
        login=mask_secret(login),
    )


def test_emissor_nacional_certificate_or_reachability() -> TestResult:
    provider = "emissor_nacional"
    action = "testar_certificado"

    docs_url = os.getenv(
        "NACIONAL_DOCS_URL",
        "https://sefin.producaorestrita.nfse.gov.br/API/SefinNacional/docs/index.html",
    )

    cert_path = os.getenv("A1_CERT_PATH", "").strip()
    cert_password = os.getenv("A1_CERT_PASSWORD", "")

    if cert_path and cert_password:
        cert_check = validate_a1_certificate()
        if not cert_check.ok:
            return to_result(
                provider,
                action,
                ok=False,
                status="FAIL",
                details="Certificado informado, mas inválido para uso no Emissor Nacional.",
                cert_status=cert_check.status,
                cert_details=cert_check.details,
            )

    try:
        resp = http_get(docs_url)
        ok = resp.status_code == 200
        status = "PASS" if ok else "FAIL"
        details = "Documentação/API do Emissor Nacional alcançável." if ok else f"HTTP {resp.status_code} ao acessar docs"

        if not (cert_path and cert_password):
            status = "BLOCKED"
            details += " Credenciais de certificado ausentes para autenticação mTLS real."

        return to_result(
            provider,
            action,
            ok=ok,
            status=status,
            details=details,
            docs_url=docs_url,
            http_status=resp.status_code,
        )
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha de conectividade com Emissor Nacional: {exc}",
            docs_url=docs_url,
        )


def test_emissor_nacional_municipal_params() -> TestResult:
    provider = "emissor_nacional"
    action = "consultar_parametros_municipais"

    endpoint = os.getenv("NACIONAL_MUNICIPAL_PARAMS_ENDPOINT", "").strip()
    municipal_code = os.getenv("NACIONAL_MUNICIPAL_CODE", "2611101")

    if not endpoint:
        return to_result(
            provider,
            action,
            ok=False,
            status="BLOCKED",
            details=(
                "Endpoint de parâmetros municipais não configurado. "
                "Defina NACIONAL_MUNICIPAL_PARAMS_ENDPOINT conforme swagger oficial."
            ),
            municipal_code=municipal_code,
        )

    url = endpoint.replace("{municipal_code}", municipal_code)
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT)
        ok = resp.status_code == 200
        return to_result(
            provider,
            action,
            ok=ok,
            status="PASS" if ok else "FAIL",
            details=f"Consulta executada com HTTP {resp.status_code}",
            municipal_code=municipal_code,
            endpoint=url,
            response_preview=resp.text[:300],
        )
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha ao consultar parâmetros municipais: {exc}",
            municipal_code=municipal_code,
            endpoint=url,
        )


def test_dns_resolution() -> TestResult:
    provider = "infra"
    action = "resolver_dns_endpoints"
    hosts = [
        "petrolina.pe.gov.br",
        "homologacao.webiss.com.br",
        "sefin.producaorestrita.nfse.gov.br",
    ]
    resolved = {}
    failures = {}

    for host in hosts:
        try:
            ip = socket.gethostbyname(host)
            resolved[host] = ip
        except Exception as exc:
            failures[host] = str(exc)

    ok = len(failures) == 0
    return to_result(
        provider,
        action,
        ok=ok,
        status="PASS" if ok else "FAIL",
        details="Resolução DNS validada." if ok else "Falha em uma ou mais resoluções DNS.",
        resolved=resolved,
        failures=failures,
    )


def test_tls_handshake() -> TestResult:
    provider = "infra"
    action = "tls_handshake_basico"
    host = "homologacao.webiss.com.br"
    port = 443

    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=REQUEST_TIMEOUT) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cipher = ssock.cipher()
                version = ssock.version()

        return to_result(
            provider,
            action,
            ok=True,
            status="PASS",
            details="Handshake TLS básico concluído.",
            host=host,
            tls_version=version,
            cipher=cipher,
        )
    except Exception as exc:
        return to_result(
            provider,
            action,
            ok=False,
            status="FAIL",
            details=f"Falha no handshake TLS: {exc}",
            host=host,
            port=port,
        )


def run_all_tests() -> dict[str, Any]:
    tests = [
        test_dns_resolution,
        test_tls_handshake,
        test_petrolina_connection,
        validate_a1_certificate,
        test_juazeiro_webiss_login,
        test_juazeiro_homolog_issue_readiness,
        test_emissor_nacional_certificate_or_reachability,
        test_emissor_nacional_municipal_params,
    ]

    results: list[TestResult] = []
    for test in tests:
        try:
            results.append(test())
        except Exception as exc:
            results.append(
                to_result(
                    provider="internal",
                    action=test.__name__,
                    ok=False,
                    status="FAIL",
                    details=f"Exceção inesperada: {exc}",
                )
            )

    summary = {
        "executed_at": now_iso(),
        "totals": {
            "PASS": sum(1 for r in results if r.status == "PASS"),
            "FAIL": sum(1 for r in results if r.status == "FAIL"),
            "BLOCKED": sum(1 for r in results if r.status == "BLOCKED"),
        },
        "results": [asdict(r) for r in results],
    }

    return summary


def main() -> None:
    load_dotenv(Path("/app/backend/.env"))
    load_dotenv(Path("/app/.env"))

    report = run_all_tests()

    out_path = Path("/app/tests/poc_nfse_core_report.json")
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nRelatório salvo em: {out_path}")


if __name__ == "__main__":
    main()
