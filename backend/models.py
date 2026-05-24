from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class TaxRegime(str, Enum):
    SIMPLES_NACIONAL = "simples_nacional"
    LUCRO_PRESUMIDO = "lucro_presumido"
    LUCRO_REAL = "lucro_real"


class NacionalEnvironment(str, Enum):
    PRODUCAO_RESTRITA = "producao_restrita"
    PRODUCAO = "producao"


class BaseEntity(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CompanyCreate(BaseModel):
    razao_social: str = Field(min_length=2, max_length=200)
    cnpj: str = Field(min_length=11, max_length=18)
    regime_tributario: TaxRegime
    municipio: str = Field(min_length=2, max_length=100)
    uf: str = Field(min_length=2, max_length=2)


class CompanyOut(BaseEntity):
    razao_social: str
    cnpj: str
    regime_tributario: TaxRegime
    municipio: str
    uf: str
    homologacao_validada: bool = False
    producao_ativada: bool = False


class CustomerCreate(BaseModel):
    company_id: str
    nome: str = Field(min_length=2, max_length=150)
    documento: str = Field(min_length=11, max_length=18)
    email: Optional[str] = None


class CustomerOut(BaseEntity):
    company_id: str
    nome: str
    documento: str
    email: Optional[str] = None


class ServiceCreate(BaseModel):
    company_id: str
    nome: str = Field(min_length=2, max_length=150)
    codigo_servico_municipal: Optional[str] = Field(default=None, max_length=20)
    valor_unitario: float = Field(gt=0)


class ServiceOut(BaseEntity):
    company_id: str
    nome: str
    codigo_servico_municipal: Optional[str] = None
    valor_unitario: float


class PetrolinaConfigUpsert(BaseModel):
    company_id: str
    login_municipal: str
    senha_municipal: str
    login_endpoint: Optional[str] = None


class JuazeiroConfigUpsert(BaseModel):
    company_id: str
    login_municipal: str
    senha_municipal: str
    certificate_id: Optional[str] = None


class NacionalConfigUpsert(BaseModel):
    company_id: str
    environment: NacionalEnvironment
    certificate_id: Optional[str] = None


class NfseActionRequest(BaseModel):
    company_id: str
    certificate_password: Optional[str] = None


class NfseActionResult(BaseModel):
    correlation_id: str
    provider: str
    action: str
    ok: bool
    status: Literal["PASS", "FAIL", "BLOCKED"]
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AuditLogOut(BaseEntity):
    company_id: str
    provider: str
    action: str
    status: Literal["PASS", "FAIL", "BLOCKED"]
    correlation_id: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    details: dict[str, Any] = Field(default_factory=dict)


class ConfiguracaoNfseMunicipalUpsert(BaseModel):
    codigo_municipio: str
    municipio: str
    uf: str
    provider: Literal["NFSE_NACIONAL", "PETROLINA_EL", "JUAZEIRO_WEBISS"]
    modo_padrao: Literal["NACIONAL", "MUNICIPAL"]
    auth_mode: Literal[
        "LOGIN_SENHA",
        "CERTIFICADO_DIGITAL",
        "CERTIFICADO_E_LOGIN_SENHA",
        "GOVBR_MANUAL",
    ]
    endpoint_producao: Optional[str] = None
    endpoint_homologacao: Optional[str] = None
    wsdl_producao: Optional[str] = None
    wsdl_homologacao: Optional[str] = None
    usa_certificado: bool = False
    usa_login_senha: bool = False
    certificado_obrigatorio: bool = False
    ativo: bool = True


class CredenciaisProviderPayload(BaseModel):
    company_id: str
    provider: Literal["NFSE_NACIONAL", "PETROLINA_EL", "JUAZEIRO_WEBISS"]
    codigo_municipio: str
    auth_mode: Literal[
        "LOGIN_SENHA",
        "CERTIFICADO_DIGITAL",
        "CERTIFICADO_E_LOGIN_SENHA",
        "GOVBR_MANUAL",
    ]
    ambiente_padrao: Literal["HOMOLOGACAO", "PRODUCAO"] = "HOMOLOGACAO"
    login_municipal: Optional[str] = None
    senha_municipal: Optional[str] = None
    certificate_id: Optional[str] = None
    endpoint_producao: Optional[str] = None
    endpoint_homologacao: Optional[str] = None
    wsdl_producao: Optional[str] = None
    wsdl_homologacao: Optional[str] = None


class FiscalTestRequest(BaseModel):
    company_id: str
    provider: Literal["NFSE_NACIONAL", "PETROLINA_EL", "JUAZEIRO_WEBISS"]
    codigo_municipio: str
    ambiente: Literal["HOMOLOGACAO", "PRODUCAO"] = "HOMOLOGACAO"
    certificate_password: Optional[str] = None


class FiscalEmitirRequest(BaseModel):
    company_id: str
    modo_emissao: Literal["NACIONAL", "MUNICIPAL"]
    ambiente: Literal["HOMOLOGACAO", "PRODUCAO"] = "HOMOLOGACAO"
    codigo_municipio: str

    tomador_nome: str
    tomador_documento: str
    tomador_endereco: str
    tomador_municipio_codigo: str
    tomador_uf: str

    codigo_servico_municipal: str
    codigo_lc_116: Optional[str] = None
    discriminacao_servico: str
    valor_servico: float
    aliquota_iss: float
    iss_retido: bool = False

    retencao_ir: float = 0
    retencao_csll: float = 0
    retencao_pis: float = 0
    retencao_cofins: float = 0

    competencia: Optional[str] = None
    serie_rps: str = "UNICA"
    numero_rps: str
    natureza_operacao: Optional[str] = None
    regime_especial_tributacao: Optional[str] = None
    optante_simples_nacional: bool = False
    incentivador_cultural: bool = False


class FiscalCancelarRequest(BaseModel):
    motivo: str = Field(min_length=3, max_length=500)


class FiscalSubstituirRequest(BaseModel):
    motivo: str = Field(min_length=3, max_length=500)
    nova_emissao: dict[str, Any]


class NotaFiscalOut(BaseEntity):
    company_id: str
    status: str
    ambiente: str
    nfse_provider: Optional[str] = None
    modo_emissao_nfse: Optional[str] = None
    codigo_municipio: Optional[str] = None
    municipio_prestacao: Optional[str] = None
    uf_prestacao: Optional[str] = None
    numero_rps: Optional[str] = None
    serie_rps: Optional[str] = None
    id_dps: Optional[str] = None
    chave_nfse: Optional[str] = None
    codigo_verificacao: Optional[str] = None
    nfse_numero: Optional[str] = None
    valor_servico: Optional[float] = None
    valor_iss: Optional[float] = None
    aliquota_iss: Optional[float] = None
    xml_envio: Optional[str] = None
    xml_retorno: Optional[str] = None
    soap_action: Optional[str] = None
    endpoint_utilizado: Optional[str] = None
    protocolo_autorizacao: Optional[str] = None
    codigo_retorno: Optional[str] = None
    mensagem_retorno: Optional[str] = None


class LogFiscalOut(BaseEntity):
    nota_fiscal_id: Optional[str] = None
    provider: str
    codigo_municipio: Optional[str] = None
    operacao: str
    ambiente: str
    endpoint: Optional[str] = None
    soap_action: Optional[str] = None
    request_xml: Optional[str] = None
    response_xml: Optional[str] = None
    request_json: Optional[dict[str, Any]] = None
    response_json: Optional[dict[str, Any]] = None
    status_http: Optional[int] = None
    codigo_retorno: Optional[str] = None
    mensagem_retorno: Optional[str] = None
    sucesso: bool = False
    erro_tecnico: Optional[str] = None


class ProductionActivationRequest(BaseModel):
    company_id: str
    confirmation_text: str


class HomologacaoValidationRequest(BaseModel):
    company_id: str
    aprovado: bool = True
