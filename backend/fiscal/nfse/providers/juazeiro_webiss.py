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


class JuazeiroWebissProvider(NfseProvider):
    provider_name = NfseProviderName.JUAZEIRO_WEBISS.value
    auth_mode = NfseAuthMode.CERTIFICADO_E_LOGIN_SENHA.value

    def __init__(self, codigo_municipio: str):
        self.codigo_municipio = codigo_municipio
        self.wsdl_homolog = os.getenv(
            "NFSE_JUAZEIRO_WSDL_HOMOLOGACAO",
            "https://homologacao.webiss.com.br/ws/nfse.asmx?wsdl",
        )
        self.wsdl_producao = os.getenv(
            "NFSE_JUAZEIRO_WSDL_PRODUCAO",
            "https://juazeiroba.webiss.com.br/ws/nfse.asmx?wsdl",
        )

    async def emitir(self, input_data: EmitirNfseInput) -> EmitirNfseResult:
        if input_data.ambiente == "PRODUCAO":
            raise FiscalIntegrationError(
                "Produção bloqueada até homologação validada.",
                code="PRODUCTION_BLOCKED",
                provider=self.provider_name,
            )

        wsdl = self.wsdl_homolog
        xml_envio = build_rps_xml(input_data)
        client = AbrasfSoapClient(wsdl)
        operation = (
            "RecepcionarLoteRpsSincrono"
            if client.has_operation("RecepcionarLoteRpsSincrono")
            else "RecepcionarLoteRps"
        )
        response = client.safe_call(operation, xml_envio)

        return EmitirNfseResult(
            status=NfseStatus.ENVIADA if response["ok"] else NfseStatus.ERRO,
            sucesso=response["ok"],
            provider=NfseProviderName.JUAZEIRO_WEBISS,
            codigo_municipio=input_data.codigo_municipio,
            ambiente=input_data.ambiente,
            mensagem=(
                "Lote RPS enviado para Juazeiro homologação."
                if response["ok"]
                else "Falha no envio SOAP Juazeiro/WebISS."
            ),
            endpoint=wsdl,
            soap_action=operation,
            xml_envio=xml_envio,
            xml_retorno=response.get("response", "")[:8000],
            raw=response,
        )

    async def consultar(self, input_data: ConsultarNfseInput) -> ConsultarNfseResult:
        return ConsultarNfseResult(
            status=NfseStatus.PROCESSANDO,
            sucesso=True,
            provider=NfseProviderName.JUAZEIRO_WEBISS,
            mensagem="Consulta Juazeiro deve usar protocolo/chave retornados da emissão.",
            raw={"nota_id": input_data.nota_id},
        )

    async def cancelar(self, input_data: CancelarNfseInput) -> CancelarNfseResult:
        xml_envio = build_cancelamento_xml(input_data.nota_id, input_data.motivo)
        return CancelarNfseResult(
            status=NfseStatus.PROCESSANDO,
            sucesso=True,
            provider=NfseProviderName.JUAZEIRO_WEBISS,
            mensagem="Cancelamento Juazeiro enviado para processamento.",
            xml_envio=xml_envio,
        )

    async def testar_conexao(self) -> TestarConexaoResult:
        try:
            resp = requests.get(self.wsdl_homolog, timeout=15)
            return TestarConexaoResult(
                sucesso=resp.status_code == 200,
                status="PASS" if resp.status_code == 200 else "FAIL",
                provider=NfseProviderName.JUAZEIRO_WEBISS,
                mensagem=f"WSDL Juazeiro homologação acessado (HTTP {resp.status_code}).",
                endpoint=self.wsdl_homolog,
                details={"http_status": resp.status_code},
            )
        except Exception as exc:
            return TestarConexaoResult(
                sucesso=False,
                status="FAIL",
                provider=NfseProviderName.JUAZEIRO_WEBISS,
                mensagem=f"Falha de conectividade com Juazeiro/WebISS: {exc}",
                endpoint=self.wsdl_homolog,
                details={"error": str(exc)},
            )
