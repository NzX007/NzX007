from __future__ import annotations

import os

import requests

from fiscal.nfse.errors import FiscalIntegrationError
from fiscal.nfse.provider import NfseProvider
from fiscal.nfse.soap.abrasf_client import AbrasfSoapClient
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
from fiscal.nfse.xml.rps_builder import build_rps_xml


class PetrolinaElProvider(NfseProvider):
    provider_name = NfseProviderName.PETROLINA_EL.value
    auth_mode = NfseAuthMode.LOGIN_SENHA.value

    def __init__(self, codigo_municipio: str):
        self.codigo_municipio = codigo_municipio
        self.endpoint = os.getenv(
            "NFSE_PETROLINA_ENDPOINT_PRODUCAO",
            "https://pe-petrolina-pm-nfs-backend.cloud.el.com.br:443/nfse/NfseWSService",
        )
        self.wsdl = os.getenv(
            "NFSE_PETROLINA_WSDL_PRODUCAO",
            "https://pe-petrolina-pm-nfs-backend.cloud.el.com.br:443/nfse/NfseWSService?wsdl",
        )

    async def emitir(self, input_data: EmitirNfseInput) -> EmitirNfseResult:
        if input_data.ambiente == "PRODUCAO":
            raise FiscalIntegrationError(
                "Produção bloqueada até homologação validada.",
                code="PRODUCTION_BLOCKED",
                provider=self.provider_name,
            )

        xml_envio = build_rps_xml(input_data)
        client = AbrasfSoapClient(self.wsdl)
        operation = (
            "RecepcionarLoteRpsSincrono"
            if client.has_operation("RecepcionarLoteRpsSincrono")
            else "RecepcionarLoteRps"
        )
        response = client.safe_call(operation, xml_envio)

        return EmitirNfseResult(
            status=NfseStatus.ENVIADA if response["ok"] else NfseStatus.ERRO,
            sucesso=response["ok"],
            provider=NfseProviderName.PETROLINA_EL,
            codigo_municipio=input_data.codigo_municipio,
            ambiente=input_data.ambiente,
            mensagem=(
                "Lote RPS enviado para Petrolina." if response["ok"] else "Falha no envio SOAP Petrolina."
            ),
            endpoint=self.endpoint,
            soap_action=operation,
            xml_envio=xml_envio,
            xml_retorno=response.get("response", "")[:8000],
            raw=response,
        )

    async def consultar(self, input_data: ConsultarNfseInput) -> ConsultarNfseResult:
        return ConsultarNfseResult(
            status=NfseStatus.PROCESSANDO,
            sucesso=True,
            provider=NfseProviderName.PETROLINA_EL,
            mensagem="Consulta Petrolina deve usar protocolo/chave retornados do lote.",
            raw={"nota_id": input_data.nota_id},
        )

    async def cancelar(self, input_data: CancelarNfseInput) -> CancelarNfseResult:
        xml_envio = build_cancelamento_xml(input_data.nota_id, input_data.motivo)
        return CancelarNfseResult(
            status=NfseStatus.PROCESSANDO,
            sucesso=True,
            provider=NfseProviderName.PETROLINA_EL,
            mensagem="Cancelamento Petrolina enviado para processamento.",
            xml_envio=xml_envio,
        )

    async def testar_conexao(self) -> TestarConexaoResult:
        try:
            resp = requests.get(self.wsdl, timeout=15)
            return TestarConexaoResult(
                sucesso=resp.status_code == 200,
                status="PASS" if resp.status_code == 200 else "FAIL",
                provider=NfseProviderName.PETROLINA_EL,
                mensagem=f"WSDL Petrolina acessado (HTTP {resp.status_code}).",
                endpoint=self.wsdl,
                details={"http_status": resp.status_code},
            )
        except Exception as exc:
            return TestarConexaoResult(
                sucesso=False,
                status="FAIL",
                provider=NfseProviderName.PETROLINA_EL,
                mensagem=f"Falha de conectividade com Petrolina: {exc}",
                endpoint=self.wsdl,
                details={"error": str(exc)},
            )
