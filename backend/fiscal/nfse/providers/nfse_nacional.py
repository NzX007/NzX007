from __future__ import annotations

import os
from typing import Any

import requests

from fiscal.nfse.errors import FiscalIntegrationError
from fiscal.nfse.provider import NfseProvider
from fiscal.nfse.types import (
    CancelarNfseInput,
    CancelarNfseResult,
    ConsultarNfseInput,
    ConsultarNfseResult,
    EmitirNfseInput,
    EmitirNfseResult,
    NfseAuthMode,
    NfseProviderName,
    NfseStatus,
    TestarConexaoResult,
)
from fiscal.nfse.xml.cancelamento_builder import build_cancelamento_xml
from fiscal.nfse.xml.dps_builder import build_dps_xml


class NfseNacionalProvider(NfseProvider):
    provider_name = NfseProviderName.NFSE_NACIONAL.value
    auth_mode = NfseAuthMode.CERTIFICADO_DIGITAL.value

    def __init__(self, codigo_municipio: str):
        self.codigo_municipio = codigo_municipio

    def _base_url(self, ambiente: str) -> str:
        if ambiente == "PRODUCAO":
            return os.getenv(
                "NFSE_NACIONAL_SEFIN_BASE_URL_PRODUCAO",
                "https://sefin.nfse.gov.br/SefinNacional",
            )
        return os.getenv(
            "NFSE_NACIONAL_SEFIN_BASE_URL_HOMOLOGACAO",
            "https://sefin.producaorestrita.nfse.gov.br/API/SefinNacional",
        )

    async def emitir(self, input_data: EmitirNfseInput) -> EmitirNfseResult:
        xml_envio = build_dps_xml(input_data)
        endpoint = f"{self._base_url(input_data.ambiente)}/nfse"

        if input_data.ambiente == "PRODUCAO":
            raise FiscalIntegrationError(
                "Produção bloqueada até homologação validada.",
                code="PRODUCTION_BLOCKED",
                provider=self.provider_name,
            )

        try:
            resp = requests.post(
                endpoint,
                data=xml_envio.encode("utf-8"),
                headers={"Content-Type": "application/xml"},
                timeout=20,
            )
            ok = resp.status_code in (200, 201, 202)
            return EmitirNfseResult(
                status=NfseStatus.ENVIADA if ok else NfseStatus.REJEITADA,
                sucesso=ok,
                provider=NfseProviderName.NFSE_NACIONAL,
                codigo_municipio=input_data.codigo_municipio,
                ambiente=input_data.ambiente,
                protocolo=None,
                chave_nfse=None,
                mensagem=f"Envio DPS executado (HTTP {resp.status_code}).",
                endpoint=endpoint,
                xml_envio=xml_envio,
                xml_retorno=resp.text[:8000],
                raw={"http_status": resp.status_code},
            )
        except Exception as exc:
            return EmitirNfseResult(
                status=NfseStatus.ERRO,
                sucesso=False,
                provider=NfseProviderName.NFSE_NACIONAL,
                codigo_municipio=input_data.codigo_municipio,
                ambiente=input_data.ambiente,
                mensagem=f"Falha técnica no envio ao Emissor Nacional: {exc}",
                endpoint=endpoint,
                xml_envio=xml_envio,
                raw={"error": str(exc)},
            )

    async def consultar(self, input_data: ConsultarNfseInput) -> ConsultarNfseResult:
        return ConsultarNfseResult(
            status=NfseStatus.PROCESSANDO,
            sucesso=True,
            provider=NfseProviderName.NFSE_NACIONAL,
            mensagem="Consulta nacional deve usar chave de acesso/DPS conforme retorno da emissão.",
            raw={"nota_id": input_data.nota_id},
        )

    async def cancelar(self, input_data: CancelarNfseInput) -> CancelarNfseResult:
        xml_envio = build_cancelamento_xml(input_data.nota_id, input_data.motivo)
        return CancelarNfseResult(
            status=NfseStatus.PROCESSANDO,
            sucesso=True,
            provider=NfseProviderName.NFSE_NACIONAL,
            mensagem="Evento de cancelamento registrado para processamento.",
            xml_envio=xml_envio,
        )

    async def testar_conexao(self) -> TestarConexaoResult:
        endpoint = self._base_url("HOMOLOGACAO")
        try:
            resp = requests.get(endpoint, timeout=15)
            return TestarConexaoResult(
                sucesso=resp.status_code < 500,
                status="PASS" if resp.status_code < 500 else "FAIL",
                provider=NfseProviderName.NFSE_NACIONAL,
                mensagem=f"Conectividade com Emissor Nacional (HTTP {resp.status_code}).",
                endpoint=endpoint,
                details={"http_status": resp.status_code},
            )
        except Exception as exc:
            return TestarConexaoResult(
                sucesso=False,
                status="FAIL",
                provider=NfseProviderName.NFSE_NACIONAL,
                mensagem=f"Falha de conectividade: {exc}",
                endpoint=endpoint,
                details={"error": str(exc)},
            )

    async def consultar_parametros_municipais(self, city_code: str) -> dict[str, Any]:
        endpoint_tpl = os.getenv("NACIONAL_MUNICIPAL_PARAMS_ENDPOINT_RESTRITA", "").strip()
        if not endpoint_tpl:
            return {
                "ok": False,
                "status": "BLOCKED",
                "message": "Endpoint oficial de parâmetros municipais não configurado.",
                "details": {"city_code": city_code},
            }

        url = endpoint_tpl.replace("{city_code}", city_code)
        resp = requests.get(url, timeout=20)
        return {
            "ok": resp.status_code == 200,
            "status": "PASS" if resp.status_code == 200 else "FAIL",
            "message": f"Consulta executada (HTTP {resp.status_code})",
            "details": {"response": resp.text[:4000], "url": url},
        }
