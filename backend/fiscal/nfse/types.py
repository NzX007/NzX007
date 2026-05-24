from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class NfseAuthMode(str, Enum):
    LOGIN_SENHA = "LOGIN_SENHA"
    CERTIFICADO_DIGITAL = "CERTIFICADO_DIGITAL"
    CERTIFICADO_E_LOGIN_SENHA = "CERTIFICADO_E_LOGIN_SENHA"
    GOVBR_MANUAL = "GOVBR_MANUAL"


class ModoEmissaoNfse(str, Enum):
    NACIONAL = "NACIONAL"
    MUNICIPAL = "MUNICIPAL"


class NfseProviderName(str, Enum):
    NFSE_NACIONAL = "NFSE_NACIONAL"
    PETROLINA_EL = "PETROLINA_EL"
    JUAZEIRO_WEBISS = "JUAZEIRO_WEBISS"


class NfseStatus(str, Enum):
    RASCUNHO = "RASCUNHO"
    VALIDANDO = "VALIDANDO"
    PENDENTE_ENVIO = "PENDENTE_ENVIO"
    ENVIADA = "ENVIADA"
    AUTORIZADA = "AUTORIZADA"
    REJEITADA = "REJEITADA"
    CANCELADA = "CANCELADA"
    ERRO = "ERRO"
    PROCESSANDO = "PROCESSANDO"


class TomadorInput(BaseModel):
    nome: str
    documento: str
    endereco: Optional[str] = None
    municipio_codigo: str
    uf: str


class ServicoInput(BaseModel):
    codigo_servico_municipal: str
    codigo_lc_116: Optional[str] = None
    discriminacao: str
    valor_servico: float
    aliquota_iss: float
    iss_retido: bool = False


class RetencoesInput(BaseModel):
    ir: float = 0
    csll: float = 0
    pis: float = 0
    cofins: float = 0


class EmitirNfseInput(BaseModel):
    company_id: str
    nota_id: str
    modo_emissao: ModoEmissaoNfse
    codigo_municipio: str
    ambiente: Literal["HOMOLOGACAO", "PRODUCAO"]
    tomador: TomadorInput
    servico: ServicoInput
    retencoes: RetencoesInput = Field(default_factory=RetencoesInput)
    serie_rps: str = "UNICA"
    numero_rps: str
    natureza_operacao: Optional[str] = None
    regime_especial_tributacao: Optional[str] = None
    optante_simples_nacional: bool = False
    incentivador_cultural: bool = False


class EmitirNfseResult(BaseModel):
    status: NfseStatus
    sucesso: bool
    provider: NfseProviderName
    codigo_municipio: str
    ambiente: Literal["HOMOLOGACAO", "PRODUCAO"]
    protocolo: Optional[str] = None
    chave_nfse: Optional[str] = None
    mensagem: str
    endpoint: Optional[str] = None
    soap_action: Optional[str] = None
    xml_envio: Optional[str] = None
    xml_retorno: Optional[str] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class ConsultarNfseInput(BaseModel):
    company_id: str
    nota_id: str


class ConsultarNfseResult(BaseModel):
    status: NfseStatus
    sucesso: bool
    provider: NfseProviderName
    mensagem: str
    chave_nfse: Optional[str] = None
    codigo_verificacao: Optional[str] = None
    xml_retorno: Optional[str] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class CancelarNfseInput(BaseModel):
    company_id: str
    nota_id: str
    motivo: str


class CancelarNfseResult(BaseModel):
    status: NfseStatus
    sucesso: bool
    provider: NfseProviderName
    mensagem: str
    protocolo: Optional[str] = None
    xml_envio: Optional[str] = None
    xml_retorno: Optional[str] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class TestarConexaoResult(BaseModel):
    sucesso: bool
    status: Literal["PASS", "FAIL", "BLOCKED"]
    provider: NfseProviderName
    mensagem: str
    endpoint: Optional[str] = None
    details: dict[str, Any] = Field(default_factory=dict)
