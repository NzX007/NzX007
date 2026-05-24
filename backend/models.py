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


class NacionalMunicipalParamsQuery(BaseModel):
    company_id: str
    city_code: str
    environment: NacionalEnvironment = NacionalEnvironment.PRODUCAO_RESTRITA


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
