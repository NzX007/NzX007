from __future__ import annotations

import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from motor.motor_asyncio import AsyncIOMotorClient

from fiscal.nfse.errors import FiscalIntegrationError
from fiscal.nfse.nfse_service import NfseService
from fiscal.nfse.registry import get_nfse_provider
from fiscal.nfse.types import (
    CancelarNfseInput,
    ConsultarNfseInput,
    EmitirNfseInput,
    ModoEmissaoNfse,
    RetencoesInput,
    ServicoInput,
    TomadorInput,
)
from models import (
    AuditLogOut,
    CompanyCreate,
    CompanyOut,
    ConfiguracaoNfseMunicipalUpsert,
    CredenciaisProviderPayload,
    CustomerCreate,
    CustomerOut,
    FiscalCancelarRequest,
    FiscalEmitirRequest,
    FiscalSubstituirRequest,
    FiscalTestRequest,
    HomologacaoValidationRequest,
    JuazeiroConfigUpsert,
    LogFiscalOut,
    NacionalConfigUpsert,
    NfseActionRequest,
    NfseActionResult,
    NotaFiscalOut,
    PetrolinaConfigUpsert,
    ProductionActivationRequest,
    ServiceCreate,
    ServiceOut,
)
from nfse_providers import (
    consult_nacional_municipal_params,
    test_juazeiro_certificate,
    test_juazeiro_homolog_issue,
    test_juazeiro_webiss_login,
    test_nacional_certificate,
    test_petrolina_connection,
)
from security_utils import (
    decrypt_bytes,
    decrypt_text,
    encrypt_bytes,
    encrypt_text,
    redact_payload,
    serialize_doc,
    validate_a1_certificate,
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

mongo_url = os.environ["MONGO_URL"]
db_name = os.environ["DB_NAME"]
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

app = FastAPI(title="ERP Brasil Fiscal API", version="2.0.0")
api_router = APIRouter(prefix="/api")

nfse_service = NfseService()
RATE_LIMIT_BUCKET: dict[str, list[float]] = {}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


async def rate_limit_dependency(request: Request) -> None:
    route_key = request.url.path
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{route_key}"
    now = time.time()

    window = RATE_LIMIT_BUCKET.get(key, [])
    window = [t for t in window if now - t <= 60]
    if len(window) >= 60:
        raise HTTPException(status_code=429, detail="Muitas requisições fiscais. Tente novamente em instantes.")
    window.append(now)
    RATE_LIMIT_BUCKET[key] = window


async def get_actor(request: Request) -> dict[str, str]:
    """
    Bypass de auth para testes locais/agent.
    Pode ser substituído por JWT/Auth real antes de deploy.
    """
    role = request.headers.get("x-user-role", "ADMIN").upper()
    email = request.headers.get("x-user-email", "dev@erp.local")
    ip = request.client.host if request.client else "unknown"
    return {"role": role, "email": email, "ip": ip}


def require_roles(*allowed: str):
    async def _dependency(actor: dict[str, str] = Depends(get_actor)) -> dict[str, str]:
        if actor["role"] not in allowed:
            raise HTTPException(status_code=403, detail="Perfil sem permissão para esta operação fiscal.")
        return actor

    return _dependency


async def get_company_or_404(company_id: str) -> dict[str, Any]:
    company = await db.companies.find_one({"id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Empresa não encontrada.")
    return company


async def get_provider_config(company_id: str, provider: str) -> dict[str, Any] | None:
    return await db.nfse_provider_configs.find_one(
        {"company_id": company_id, "provider": provider}
    )


async def get_certificate_doc(cert_id: str) -> dict[str, Any] | None:
    return await db.certificates.find_one({"id": cert_id})


async def add_audit_log(
    company_id: str,
    provider: str,
    action: str,
    result: NfseActionResult,
    payload: dict[str, Any],
) -> None:
    doc = {
        "id": str(uuid.uuid4()),
        "company_id": company_id,
        "provider": provider,
        "action": action,
        "status": result.status,
        "correlation_id": result.correlation_id,
        "message": result.message,
        "payload": redact_payload(payload),
        "details": redact_payload(result.details),
        "created_at": now_utc(),
    }
    await db.audit_logs.insert_one(doc)


async def add_fiscal_log(
    *,
    company_id: str,
    nota_fiscal_id: str | None,
    provider: str,
    codigo_municipio: str | None,
    operacao: str,
    ambiente: str,
    endpoint: str | None,
    soap_action: str | None,
    request_xml: str | None,
    response_xml: str | None,
    request_json: dict[str, Any] | None,
    response_json: dict[str, Any] | None,
    status_http: int | None,
    sucesso: bool,
    erro_tecnico: str | None = None,
) -> None:
    log_doc = {
        "id": str(uuid.uuid4()),
        "company_id": company_id,
        "nota_fiscal_id": nota_fiscal_id,
        "provider": provider,
        "codigo_municipio": codigo_municipio,
        "operacao": operacao,
        "ambiente": ambiente,
        "endpoint": endpoint,
        "soap_action": soap_action,
        "request_xml": request_xml,
        "response_xml": response_xml,
        "request_json": redact_payload(request_json or {}),
        "response_json": redact_payload(response_json or {}),
        "status_http": status_http,
        "sucesso": sucesso,
        "erro_tecnico": erro_tecnico,
        "created_at": now_utc(),
    }
    await db.fiscal_logs.insert_one(log_doc)


def build_result(provider: str, action: str, output: dict[str, Any]) -> NfseActionResult:
    return NfseActionResult(
        correlation_id=str(uuid.uuid4()),
        provider=provider,
        action=action,
        ok=output.get("ok", False),
        status=output.get("status", "FAIL"),
        message=output.get("message", "Falha não especificada."),
        details=output.get("details", {}),
    )


def safe_decrypt_text(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return decrypt_text(value)
    except Exception:
        return None


def safe_decrypt_bytes(value: str | None) -> bytes | None:
    if not value:
        return None
    try:
        return decrypt_bytes(value)
    except Exception:
        return None


def provider_key(provider_name: str) -> str:
    mapping = {
        "NFSE_NACIONAL": "emissor_nacional",
        "PETROLINA_EL": "petrolina",
        "JUAZEIRO_WEBISS": "juazeiro_webiss",
    }
    return mapping[provider_name]


async def upsert_provider_credentials(payload: CredenciaisProviderPayload) -> dict[str, Any]:
    await get_company_or_404(payload.company_id)
    key = provider_key(payload.provider)

    update_doc: dict[str, Any] = {
        "company_id": payload.company_id,
        "provider": key,
        "provider_label": payload.provider,
        "codigo_municipio": payload.codigo_municipio,
        "auth_mode": payload.auth_mode,
        "ambiente_padrao": payload.ambiente_padrao,
        "updated_at": now_utc(),
    }

    if payload.login_municipal is not None:
        update_doc["login_municipal"] = payload.login_municipal
    if payload.senha_municipal:
        update_doc["senha_municipal_encrypted"] = encrypt_text(payload.senha_municipal)
    if payload.certificate_id is not None:
        update_doc["certificate_id"] = payload.certificate_id
    if payload.endpoint_producao is not None:
        update_doc["endpoint_producao"] = payload.endpoint_producao
    if payload.endpoint_homologacao is not None:
        update_doc["endpoint_homologacao"] = payload.endpoint_homologacao
    if payload.wsdl_producao is not None:
        update_doc["wsdl_producao"] = payload.wsdl_producao
    if payload.wsdl_homologacao is not None:
        update_doc["wsdl_homologacao"] = payload.wsdl_homologacao

    await db.nfse_provider_configs.update_one(
        {"company_id": payload.company_id, "provider": key},
        {"$set": update_doc},
        upsert=True,
    )
    return {"ok": True, "message": "Credenciais atualizadas com segurança."}


async def ensure_default_municipal_configs() -> None:
    seeds = [
        ConfiguracaoNfseMunicipalUpsert(
            codigo_municipio="2611101",
            municipio="Petrolina",
            uf="PE",
            provider="PETROLINA_EL",
            modo_padrao="MUNICIPAL",
            auth_mode="LOGIN_SENHA",
            endpoint_producao=os.getenv(
                "NFSE_PETROLINA_ENDPOINT_PRODUCAO",
                "https://pe-petrolina-pm-nfs-backend.cloud.el.com.br:443/nfse/NfseWSService",
            ),
            wsdl_producao=os.getenv(
                "NFSE_PETROLINA_WSDL_PRODUCAO",
                "https://pe-petrolina-pm-nfs-backend.cloud.el.com.br:443/nfse/NfseWSService?wsdl",
            ),
            usa_certificado=False,
            usa_login_senha=True,
            certificado_obrigatorio=False,
            ativo=True,
        ),
        ConfiguracaoNfseMunicipalUpsert(
            codigo_municipio="2918407",
            municipio="Juazeiro",
            uf="BA",
            provider="JUAZEIRO_WEBISS",
            modo_padrao="MUNICIPAL",
            auth_mode="CERTIFICADO_E_LOGIN_SENHA",
            endpoint_producao=os.getenv(
                "NFSE_JUAZEIRO_ENDPOINT_PRODUCAO",
                "https://juazeiroba.webiss.com.br/ws/nfse.asmx",
            ),
            wsdl_producao=os.getenv(
                "NFSE_JUAZEIRO_WSDL_PRODUCAO",
                "https://juazeiroba.webiss.com.br/ws/nfse.asmx?wsdl",
            ),
            endpoint_homologacao=os.getenv(
                "NFSE_JUAZEIRO_ENDPOINT_HOMOLOGACAO",
                "https://homologacao.webiss.com.br/ws/nfse.asmx",
            ),
            wsdl_homologacao=os.getenv(
                "NFSE_JUAZEIRO_WSDL_HOMOLOGACAO",
                "https://homologacao.webiss.com.br/ws/nfse.asmx?wsdl",
            ),
            usa_certificado=True,
            usa_login_senha=True,
            certificado_obrigatorio=True,
            ativo=True,
        ),
    ]

    for item in seeds:
        await db.configuracao_nfse_municipal.update_one(
            {"codigo_municipio": item.codigo_municipio},
            {"$set": item.model_dump()},
            upsert=True,
        )


@api_router.get("/")
async def root() -> dict[str, str]:
    return {"message": "ERP Brasil Fiscal API online"}


@api_router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@api_router.post("/companies", response_model=CompanyOut)
async def create_company(payload: CompanyCreate) -> CompanyOut:
    doc = {
        "id": str(uuid.uuid4()),
        **payload.model_dump(),
        "homologacao_validada": False,
        "producao_ativada": False,
        "created_at": now_utc(),
    }
    await db.companies.insert_one(doc)
    return CompanyOut(**doc)


@api_router.get("/companies", response_model=list[CompanyOut])
async def list_companies() -> list[CompanyOut]:
    rows = await db.companies.find({}).sort("created_at", -1).to_list(500)
    return [CompanyOut(**serialize_doc(r)) for r in rows]


@api_router.post("/customers", response_model=CustomerOut)
async def create_customer(payload: CustomerCreate) -> CustomerOut:
    await get_company_or_404(payload.company_id)
    doc = {
        "id": str(uuid.uuid4()),
        **payload.model_dump(),
        "created_at": now_utc(),
    }
    await db.customers.insert_one(doc)
    return CustomerOut(**doc)


@api_router.get("/customers", response_model=list[CustomerOut])
async def list_customers(company_id: str = Query(...)) -> list[CustomerOut]:
    await get_company_or_404(company_id)
    rows = (
        await db.customers.find({"company_id": company_id})
        .sort("created_at", -1)
        .to_list(1000)
    )
    return [CustomerOut(**serialize_doc(r)) for r in rows]


@api_router.post("/services", response_model=ServiceOut)
async def create_service(payload: ServiceCreate) -> ServiceOut:
    await get_company_or_404(payload.company_id)
    doc = {
        "id": str(uuid.uuid4()),
        **payload.model_dump(),
        "created_at": now_utc(),
    }
    await db.services.insert_one(doc)
    return ServiceOut(**doc)


@api_router.get("/services", response_model=list[ServiceOut])
async def list_services(company_id: str = Query(...)) -> list[ServiceOut]:
    await get_company_or_404(company_id)
    rows = (
        await db.services.find({"company_id": company_id})
        .sort("created_at", -1)
        .to_list(1000)
    )
    return [ServiceOut(**serialize_doc(r)) for r in rows]


# --------------------------------------------
# Configurações NFS-e (compat + nova API)
# --------------------------------------------
@api_router.put("/nfse/petrolina/config")
async def upsert_petrolina_config(payload: PetrolinaConfigUpsert) -> dict[str, Any]:
    return await upsert_provider_credentials(
        CredenciaisProviderPayload(
            company_id=payload.company_id,
            provider="PETROLINA_EL",
            codigo_municipio="2611101",
            auth_mode="LOGIN_SENHA",
            ambiente_padrao="HOMOLOGACAO",
            login_municipal=payload.login_municipal,
            senha_municipal=payload.senha_municipal,
            endpoint_producao=payload.login_endpoint,
        )
    )


@api_router.put("/nfse/juazeiro/config")
async def upsert_juazeiro_config(payload: JuazeiroConfigUpsert) -> dict[str, Any]:
    return await upsert_provider_credentials(
        CredenciaisProviderPayload(
            company_id=payload.company_id,
            provider="JUAZEIRO_WEBISS",
            codigo_municipio="2918407",
            auth_mode="CERTIFICADO_E_LOGIN_SENHA",
            ambiente_padrao="HOMOLOGACAO",
            login_municipal=payload.login_municipal,
            senha_municipal=payload.senha_municipal,
            certificate_id=payload.certificate_id,
        )
    )


@api_router.put("/nfse/nacional/config")
async def upsert_nacional_config(payload: NacionalConfigUpsert) -> dict[str, Any]:
    return await upsert_provider_credentials(
        CredenciaisProviderPayload(
            company_id=payload.company_id,
            provider="NFSE_NACIONAL",
            codigo_municipio="0000000",
            auth_mode="CERTIFICADO_DIGITAL",
            ambiente_padrao="PRODUCAO" if payload.environment.value == "producao" else "HOMOLOGACAO",
            certificate_id=payload.certificate_id,
        )
    )


@api_router.get("/nfse/config/{company_id}")
@api_router.get("/fiscal/nfse/configuracoes/{company_id}")
async def get_nfse_configs(company_id: str) -> dict[str, Any]:
    await get_company_or_404(company_id)
    rows = await db.nfse_provider_configs.find({"company_id": company_id}).to_list(20)

    mapped: dict[str, Any] = {
        "petrolina": None,
        "juazeiro_webiss": None,
        "emissor_nacional": None,
    }

    for row in rows:
        provider = row.get("provider")
        if provider == "petrolina":
            mapped[provider] = {
                "login_municipal": row.get("login_municipal", ""),
                "has_senha_municipal": bool(row.get("senha_municipal_encrypted")),
                "login_endpoint": row.get("endpoint_producao") or row.get("login_endpoint"),
                "last_test_at": row.get("last_test_at"),
            }
        elif provider == "juazeiro_webiss":
            mapped[provider] = {
                "login_municipal": row.get("login_municipal", ""),
                "has_senha_municipal": bool(row.get("senha_municipal_encrypted")),
                "certificate_id": row.get("certificate_id"),
                "endpoint_homologacao": row.get("endpoint_homologacao"),
                "endpoint_producao": row.get("endpoint_producao"),
                "wsdl_homologacao": row.get("wsdl_homologacao"),
                "wsdl_producao": row.get("wsdl_producao"),
                "last_test_at": row.get("last_test_at"),
            }
        elif provider == "emissor_nacional":
            mapped[provider] = {
                "environment": row.get("ambiente_padrao", "HOMOLOGACAO").lower(),
                "certificate_id": row.get("certificate_id"),
                "last_test_at": row.get("last_test_at"),
            }

    municipal = await db.configuracao_nfse_municipal.find({"ativo": True}).to_list(20)

    return {
        "providers": mapped,
        "municipal_configs": serialize_doc(municipal),
    }


@api_router.post("/fiscal/nfse/configuracoes/credenciais")
async def upsert_credentials_route(
    payload: CredenciaisProviderPayload,
    _: None = Depends(rate_limit_dependency),
    actor: dict[str, str] = Depends(require_roles("ADMIN", "OPERADOR")),
) -> dict[str, Any]:
    result = await upsert_provider_credentials(payload)
    await add_fiscal_log(
        company_id=payload.company_id,
        nota_fiscal_id=None,
        provider=payload.provider,
        codigo_municipio=payload.codigo_municipio,
        operacao="ATUALIZAR_CREDENCIAIS",
        ambiente=payload.ambiente_padrao,
        endpoint=None,
        soap_action=None,
        request_xml=None,
        response_xml=None,
        request_json=payload.model_dump(),
        response_json={"ok": True},
        status_http=200,
        sucesso=True,
    )
    return {**result, "updated_by": actor["email"]}


@api_router.post("/nfse/certificates/upload")
@api_router.post("/fiscal/nfse/certificados/upload")
async def upload_certificate(
    company_id: str = Form(...),
    provider: str = Form(...),
    cert_password: str = Form(...),
    persist_password: bool = Form(False),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    await get_company_or_404(company_id)

    filename = file.filename or "certificate.pfx"
    if not filename.lower().endswith((".pfx", ".p12")):
        raise HTTPException(status_code=400, detail="Somente arquivos .pfx/.p12 são aceitos.")

    cert_bytes = await file.read()
    if not cert_bytes:
        raise HTTPException(status_code=400, detail="Arquivo de certificado vazio.")

    validation = validate_a1_certificate(cert_bytes, cert_password)
    if not validation.get("ok"):
        raise HTTPException(status_code=400, detail=validation.get("message", "Certificado inválido."))

    cert_id = str(uuid.uuid4())
    cert_doc = {
        "id": cert_id,
        "company_id": company_id,
        "provider": provider,
        "filename": filename,
        "encrypted_content": encrypt_bytes(cert_bytes),
        "encrypted_password": encrypt_text(cert_password) if persist_password else None,
        "validation": validation.get("details", {}),
        "created_at": now_utc(),
    }
    await db.certificates.insert_one(cert_doc)

    await add_fiscal_log(
        company_id=company_id,
        nota_fiscal_id=None,
        provider=provider,
        codigo_municipio=None,
        operacao="UPLOAD_CERTIFICADO_A1",
        ambiente="HOMOLOGACAO",
        endpoint=None,
        soap_action=None,
        request_xml=None,
        response_xml=None,
        request_json={"provider": provider, "filename": filename},
        response_json={"validation": validation.get("details", {})},
        status_http=200,
        sucesso=True,
    )

    return {
        "ok": True,
        "certificate_id": cert_id,
        "message": "Certificado A1 validado e armazenado com segurança.",
        "validation": validation.get("details", {}),
    }


# --------------------------------------------
# Testes técnicos por provedor
# --------------------------------------------
@api_router.post("/fiscal/nfse/testar-conexao", response_model=NfseActionResult)
async def fiscal_test_connection(
    payload: FiscalTestRequest,
    _: None = Depends(rate_limit_dependency),
) -> NfseActionResult:
    modo = ModoEmissaoNfse.NACIONAL if payload.provider == "NFSE_NACIONAL" else ModoEmissaoNfse.MUNICIPAL
    provider = get_nfse_provider(codigo_municipio=payload.codigo_municipio, modo=modo)
    output = (await provider.testar_conexao()).model_dump()
    result = build_result(payload.provider, "testar_conexao", {
        "ok": output["sucesso"],
        "status": output["status"],
        "message": output["mensagem"],
        "details": output.get("details", {}),
    })

    await add_audit_log(payload.company_id, payload.provider, "testar_conexao", result, payload.model_dump())
    await db.nfse_provider_configs.update_one(
        {"company_id": payload.company_id, "provider": provider_key(payload.provider)},
        {"$set": {"last_test_at": now_utc(), "last_test_status": result.status}},
        upsert=True,
    )
    return result


@api_router.post("/fiscal/nfse/testar-certificado", response_model=NfseActionResult)
async def fiscal_test_certificate(
    payload: FiscalTestRequest,
    _: None = Depends(rate_limit_dependency),
) -> NfseActionResult:
    cfg = await get_provider_config(payload.company_id, provider_key(payload.provider))
    cert_id = cfg.get("certificate_id") if cfg else None

    if not cert_id:
        result = build_result(payload.provider, "testar_certificado", {
            "ok": False,
            "status": "BLOCKED",
            "message": "Nenhum certificado A1 vinculado ao provider.",
            "details": {"next_steps": ["Fazer upload do A1", "Salvar configuração"]},
        })
        await add_audit_log(payload.company_id, payload.provider, "testar_certificado", result, payload.model_dump())
        return result

    cert_doc = await get_certificate_doc(cert_id)
    cert_bytes = safe_decrypt_bytes(cert_doc["encrypted_content"]) if cert_doc else None

    cert_password = payload.certificate_password
    if not cert_password and cert_doc and cert_doc.get("encrypted_password"):
        cert_password = safe_decrypt_text(cert_doc["encrypted_password"])

    validation = test_juazeiro_certificate if payload.provider == "JUAZEIRO_WEBISS" else test_nacional_certificate

    if payload.provider == "JUAZEIRO_WEBISS":
        output = await validation(cert_bytes, cert_password)
    else:
        environment = "producao_restrita" if payload.ambiente == "HOMOLOGACAO" else "producao"
        output = await validation(cert_bytes, cert_password, environment)

    result = build_result(payload.provider, "testar_certificado", output)
    await add_audit_log(payload.company_id, payload.provider, "testar_certificado", result, payload.model_dump())
    return result


@api_router.post("/fiscal/nfse/testar-login", response_model=NfseActionResult)
async def fiscal_test_login(
    payload: FiscalTestRequest,
    _: None = Depends(rate_limit_dependency),
) -> NfseActionResult:
    cfg = await get_provider_config(payload.company_id, provider_key(payload.provider))
    if not cfg:
        raise HTTPException(status_code=400, detail="Configuração do provider não encontrada.")

    login = cfg.get("login_municipal")
    senha = safe_decrypt_text(cfg.get("senha_municipal_encrypted"))

    if payload.provider == "PETROLINA_EL":
        output = await test_petrolina_connection(
            login_municipal=login,
            senha_municipal=senha,
            login_endpoint=cfg.get("endpoint_producao") or cfg.get("login_endpoint") or os.getenv("PETROLINA_LOGIN_ENDPOINT"),
        )
    else:
        output = await test_juazeiro_webiss_login(login, senha)

    result = build_result(payload.provider, "testar_login", output)
    await add_audit_log(payload.company_id, payload.provider, "testar_login", result, payload.model_dump())
    return result


# compat routes existentes
@api_router.post("/nfse/petrolina/test-connection", response_model=NfseActionResult)
async def petrolina_test_connection(payload: NfseActionRequest) -> NfseActionResult:
    return await fiscal_test_login(
        FiscalTestRequest(
            company_id=payload.company_id,
            provider="PETROLINA_EL",
            codigo_municipio="2611101",
            ambiente="HOMOLOGACAO",
            certificate_password=payload.certificate_password,
        )
    )


@api_router.post("/nfse/juazeiro/test-certificate", response_model=NfseActionResult)
async def juazeiro_test_certificate_route(payload: NfseActionRequest) -> NfseActionResult:
    return await fiscal_test_certificate(
        FiscalTestRequest(
            company_id=payload.company_id,
            provider="JUAZEIRO_WEBISS",
            codigo_municipio="2918407",
            ambiente="HOMOLOGACAO",
            certificate_password=payload.certificate_password,
        )
    )


@api_router.post("/nfse/juazeiro/test-webiss-login", response_model=NfseActionResult)
async def juazeiro_test_login_route(payload: NfseActionRequest) -> NfseActionResult:
    return await fiscal_test_login(
        FiscalTestRequest(
            company_id=payload.company_id,
            provider="JUAZEIRO_WEBISS",
            codigo_municipio="2918407",
            ambiente="HOMOLOGACAO",
            certificate_password=payload.certificate_password,
        )
    )


@api_router.post("/nfse/juazeiro/test-homolog-issue", response_model=NfseActionResult)
async def juazeiro_test_homolog_issue(payload: NfseActionRequest) -> NfseActionResult:
    cfg = await get_provider_config(payload.company_id, "juazeiro_webiss")
    if not cfg:
        raise HTTPException(status_code=400, detail="Configuração Juazeiro/WebISS não encontrada.")

    cert_doc = await get_certificate_doc(cfg.get("certificate_id", "")) if cfg.get("certificate_id") else None
    cert_bytes = safe_decrypt_bytes(cert_doc["encrypted_content"]) if cert_doc else None
    cert_password = payload.certificate_password
    if not cert_password and cert_doc and cert_doc.get("encrypted_password"):
        cert_password = safe_decrypt_text(cert_doc["encrypted_password"])

    senha = safe_decrypt_text(cfg.get("senha_municipal_encrypted"))
    output = await test_juazeiro_homolog_issue(cert_bytes, cert_password, cfg.get("login_municipal"), senha)
    result = build_result("JUAZEIRO_WEBISS", "testar_emissao_homologacao", output)
    await add_audit_log(payload.company_id, "JUAZEIRO_WEBISS", "testar_emissao_homologacao", result, payload.model_dump())
    return result


@api_router.post("/nfse/nacional/test-certificate", response_model=NfseActionResult)
async def nacional_test_certificate_route(payload: NfseActionRequest) -> NfseActionResult:
    return await fiscal_test_certificate(
        FiscalTestRequest(
            company_id=payload.company_id,
            provider="NFSE_NACIONAL",
            codigo_municipio="0000000",
            ambiente="HOMOLOGACAO",
            certificate_password=payload.certificate_password,
        )
    )


@api_router.get("/fiscal/nfse/parametros-municipais", response_model=NfseActionResult)
@api_router.get("/nfse/nacional/municipal-params", response_model=NfseActionResult)
async def nacional_municipal_params(
    company_id: str = Query(...),
    city: str = Query(...),
    environment: str = Query("producao_restrita"),
) -> NfseActionResult:
    await get_company_or_404(company_id)
    output = await consult_nacional_municipal_params(city, environment)
    result = build_result("NFSE_NACIONAL", "consultar_parametros_municipais", output)
    await add_audit_log(
        company_id,
        "NFSE_NACIONAL",
        "consultar_parametros_municipais",
        result,
        {"city": city, "environment": environment},
    )
    return result


# --------------------------------------------
# Rotas internas fiscais (emitir/consultar/cancelar/substituir)
# --------------------------------------------
@api_router.post("/fiscal/nfse/emitir")
async def fiscal_emitir_nfse(
    payload: FiscalEmitirRequest,
    _: None = Depends(rate_limit_dependency),
    actor: dict[str, str] = Depends(require_roles("ADMIN", "OPERADOR")),
) -> dict[str, Any]:
    company = await get_company_or_404(payload.company_id)

    if payload.ambiente == "PRODUCAO":
        if not company.get("homologacao_validada"):
            raise HTTPException(
                status_code=400,
                detail="Produção bloqueada: valide homologação com contador/responsável fiscal antes da ativação.",
            )
        if not company.get("producao_ativada"):
            raise HTTPException(
                status_code=400,
                detail="Produção bloqueada: ativação manual necessária por ADMIN.",
            )

    nota_id = str(uuid.uuid4())

    provider_name = "NFSE_NACIONAL"
    if payload.modo_emissao == "MUNICIPAL":
        provider_name = "PETROLINA_EL" if payload.codigo_municipio == "2611101" else "JUAZEIRO_WEBISS"

    note_doc = {
        "id": nota_id,
        "company_id": payload.company_id,
        "status": "VALIDANDO",
        "ambiente": payload.ambiente,
        "nfse_provider": provider_name,
        "modo_emissao_nfse": payload.modo_emissao,
        "codigo_municipio": payload.codigo_municipio,
        "municipio_prestacao": payload.codigo_municipio,
        "uf_prestacao": "PE" if payload.codigo_municipio == "2611101" else "BA",
        "numero_rps": payload.numero_rps,
        "serie_rps": payload.serie_rps,
        "valor_servico": payload.valor_servico,
        "aliquota_iss": payload.aliquota_iss,
        "created_at": now_utc(),
        "updated_at": now_utc(),
    }
    await db.nfse_notes.insert_one(note_doc)

    emitir_input = EmitirNfseInput(
        company_id=payload.company_id,
        nota_id=nota_id,
        modo_emissao=ModoEmissaoNfse(payload.modo_emissao),
        codigo_municipio=payload.codigo_municipio,
        ambiente=payload.ambiente,
        tomador=TomadorInput(
            nome=payload.tomador_nome,
            documento=payload.tomador_documento,
            endereco=payload.tomador_endereco,
            municipio_codigo=payload.tomador_municipio_codigo,
            uf=payload.tomador_uf,
        ),
        servico=ServicoInput(
            codigo_servico_municipal=payload.codigo_servico_municipal,
            codigo_lc_116=payload.codigo_lc_116,
            discriminacao=payload.discriminacao_servico,
            valor_servico=payload.valor_servico,
            aliquota_iss=payload.aliquota_iss,
            iss_retido=payload.iss_retido,
        ),
        retencoes=RetencoesInput(
            ir=payload.retencao_ir,
            csll=payload.retencao_csll,
            pis=payload.retencao_pis,
            cofins=payload.retencao_cofins,
        ),
        serie_rps=payload.serie_rps,
        numero_rps=payload.numero_rps,
        natureza_operacao=payload.natureza_operacao,
        regime_especial_tributacao=payload.regime_especial_tributacao,
        optante_simples_nacional=payload.optante_simples_nacional,
        incentivador_cultural=payload.incentivador_cultural,
    )

    try:
        result = await nfse_service.emitir(emitir_input)
    except FiscalIntegrationError as exc:
        await db.nfse_notes.update_one(
            {"id": nota_id},
            {
                "$set": {
                    "status": "ERRO",
                    "mensagem_retorno": str(exc),
                    "updated_at": now_utc(),
                }
            },
        )
        await add_fiscal_log(
            company_id=payload.company_id,
            nota_fiscal_id=nota_id,
            provider=provider_name,
            codigo_municipio=payload.codigo_municipio,
            operacao="EMITIR",
            ambiente=payload.ambiente,
            endpoint=None,
            soap_action=None,
            request_xml=None,
            response_xml=None,
            request_json=payload.model_dump(),
            response_json=exc.to_dict(),
            status_http=400,
            sucesso=False,
            erro_tecnico=str(exc),
        )
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await db.nfse_notes.update_one(
        {"id": nota_id},
        {
            "$set": {
                "status": result.status.value,
                "endpoint_utilizado": result.endpoint,
                "soap_action": result.soap_action,
                "xml_envio": result.xml_envio,
                "xml_retorno": result.xml_retorno,
                "protocolo_autorizacao": result.protocolo,
                "chave_nfse": result.chave_nfse,
                "mensagem_retorno": result.mensagem,
                "updated_at": now_utc(),
            }
        },
    )

    await add_fiscal_log(
        company_id=payload.company_id,
        nota_fiscal_id=nota_id,
        provider=provider_name,
        codigo_municipio=payload.codigo_municipio,
        operacao="EMITIR",
        ambiente=payload.ambiente,
        endpoint=result.endpoint,
        soap_action=result.soap_action,
        request_xml=result.xml_envio,
        response_xml=result.xml_retorno,
        request_json=payload.model_dump(),
        response_json=result.raw,
        status_http=result.raw.get("http_status") if isinstance(result.raw, dict) else None,
        sucesso=result.sucesso,
        erro_tecnico=None if result.sucesso else result.mensagem,
    )

    await add_audit_log(
        payload.company_id,
        provider_name,
        "emitir_nfse",
        build_result(provider_name, "emitir_nfse", {
            "ok": result.sucesso,
            "status": "PASS" if result.sucesso else "FAIL",
            "message": result.mensagem,
            "details": {"nota_id": nota_id, "status_nfse": result.status.value},
        }),
        payload.model_dump(),
    )

    note = await db.nfse_notes.find_one({"id": nota_id})
    return {
        "nota": serialize_doc(note),
        "provider_message": result.mensagem,
        "warning_fiscal": (
            "Esta emissão depende da configuração fiscal correta da empresa, do município, "
            "do serviço prestado e do regime tributário. Valide as regras com o contador "
            "ou responsável fiscal antes de emitir em produção."
        ),
        "processed_by": actor["email"],
    }


@api_router.get("/fiscal/nfse/{nota_id}/consultar")
async def fiscal_consultar_nfse(
    nota_id: str,
    _: None = Depends(rate_limit_dependency),
    actor: dict[str, str] = Depends(require_roles("ADMIN", "OPERADOR")),
) -> dict[str, Any]:
    note = await db.nfse_notes.find_one({"id": nota_id})
    if not note:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada.")

    modo = ModoEmissaoNfse(note.get("modo_emissao_nfse", "MUNICIPAL"))
    result = await nfse_service.consultar(
        ConsultarNfseInput(company_id=note["company_id"], nota_id=nota_id),
        codigo_municipio=note.get("codigo_municipio", "0000000"),
        modo=modo,
    )

    await db.nfse_notes.update_one(
        {"id": nota_id},
        {
            "$set": {
                "status": result.status.value,
                "chave_nfse": result.chave_nfse or note.get("chave_nfse"),
                "codigo_verificacao": result.codigo_verificacao,
                "xml_retorno": result.xml_retorno or note.get("xml_retorno"),
                "mensagem_retorno": result.mensagem,
                "updated_at": now_utc(),
            }
        },
    )

    await add_fiscal_log(
        company_id=note["company_id"],
        nota_fiscal_id=nota_id,
        provider=note.get("nfse_provider", "UNKNOWN"),
        codigo_municipio=note.get("codigo_municipio"),
        operacao="CONSULTAR",
        ambiente=note.get("ambiente", "HOMOLOGACAO"),
        endpoint=None,
        soap_action=None,
        request_xml=None,
        response_xml=result.xml_retorno,
        request_json={"nota_id": nota_id},
        response_json=result.raw,
        status_http=None,
        sucesso=result.sucesso,
        erro_tecnico=None if result.sucesso else result.mensagem,
    )

    updated = await db.nfse_notes.find_one({"id": nota_id})
    return {"nota": serialize_doc(updated), "checked_by": actor["email"]}


@api_router.post("/fiscal/nfse/{nota_id}/cancelar")
async def fiscal_cancelar_nfse(
    nota_id: str,
    payload: FiscalCancelarRequest,
    _: None = Depends(rate_limit_dependency),
    actor: dict[str, str] = Depends(require_roles("ADMIN", "OPERADOR")),
) -> dict[str, Any]:
    note = await db.nfse_notes.find_one({"id": nota_id})
    if not note:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada.")

    modo = ModoEmissaoNfse(note.get("modo_emissao_nfse", "MUNICIPAL"))
    result = await nfse_service.cancelar(
        CancelarNfseInput(company_id=note["company_id"], nota_id=nota_id, motivo=payload.motivo),
        codigo_municipio=note.get("codigo_municipio", "0000000"),
        modo=modo,
    )

    await db.nfse_notes.update_one(
        {"id": nota_id},
        {
            "$set": {
                "status": result.status.value,
                "xml_envio": result.xml_envio or note.get("xml_envio"),
                "xml_retorno": result.xml_retorno or note.get("xml_retorno"),
                "mensagem_retorno": result.mensagem,
                "updated_at": now_utc(),
            }
        },
    )

    await add_fiscal_log(
        company_id=note["company_id"],
        nota_fiscal_id=nota_id,
        provider=note.get("nfse_provider", "UNKNOWN"),
        codigo_municipio=note.get("codigo_municipio"),
        operacao="CANCELAR",
        ambiente=note.get("ambiente", "HOMOLOGACAO"),
        endpoint=None,
        soap_action=None,
        request_xml=result.xml_envio,
        response_xml=result.xml_retorno,
        request_json=payload.model_dump(),
        response_json=result.raw,
        status_http=None,
        sucesso=result.sucesso,
        erro_tecnico=None if result.sucesso else result.mensagem,
    )

    updated = await db.nfse_notes.find_one({"id": nota_id})
    return {"nota": serialize_doc(updated), "cancelled_by": actor["email"]}


@api_router.post("/fiscal/nfse/{nota_id}/substituir")
async def fiscal_substituir_nfse(
    nota_id: str,
    payload: FiscalSubstituirRequest,
    _: None = Depends(rate_limit_dependency),
    actor: dict[str, str] = Depends(require_roles("ADMIN", "OPERADOR")),
) -> dict[str, Any]:
    note = await db.nfse_notes.find_one({"id": nota_id})
    if not note:
        raise HTTPException(status_code=404, detail="Nota fiscal não encontrada.")

    await db.nfse_notes.update_one(
        {"id": nota_id},
        {
            "$set": {
                "status": "CANCELADA",
                "mensagem_retorno": f"Substituição solicitada: {payload.motivo}",
                "updated_at": now_utc(),
            }
        },
    )

    await add_fiscal_log(
        company_id=note["company_id"],
        nota_fiscal_id=nota_id,
        provider=note.get("nfse_provider", "UNKNOWN"),
        codigo_municipio=note.get("codigo_municipio"),
        operacao="SUBSTITUIR",
        ambiente=note.get("ambiente", "HOMOLOGACAO"),
        endpoint=None,
        soap_action=None,
        request_xml=None,
        response_xml=None,
        request_json=payload.model_dump(),
        response_json={"status": "PROCESSANDO"},
        status_http=202,
        sucesso=True,
    )

    return {
        "ok": True,
        "message": "Substituição registrada. Emissão substituta deve ser enviada na próxima etapa.",
        "requested_by": actor["email"],
    }


@api_router.get("/fiscal/nfse/notas", response_model=list[NotaFiscalOut])
async def list_nfse_notes(company_id: str = Query(...), limit: int = Query(200, ge=1, le=500)) -> list[NotaFiscalOut]:
    await get_company_or_404(company_id)
    rows = await db.nfse_notes.find({"company_id": company_id}).sort("created_at", -1).to_list(limit)
    return [NotaFiscalOut(**serialize_doc(r)) for r in rows]


@api_router.get("/fiscal/nfse/{nota_id}/xml-envio")
async def download_xml_envio(nota_id: str) -> PlainTextResponse:
    note = await db.nfse_notes.find_one({"id": nota_id})
    if not note or not note.get("xml_envio"):
        raise HTTPException(status_code=404, detail="XML de envio não encontrado.")
    return PlainTextResponse(content=note["xml_envio"], media_type="application/xml")


@api_router.get("/fiscal/nfse/{nota_id}/xml-retorno")
async def download_xml_retorno(nota_id: str) -> PlainTextResponse:
    note = await db.nfse_notes.find_one({"id": nota_id})
    if not note or not note.get("xml_retorno"):
        raise HTTPException(status_code=404, detail="XML de retorno não encontrado.")
    return PlainTextResponse(content=note["xml_retorno"], media_type="application/xml")


@api_router.get("/fiscal/logs", response_model=list[LogFiscalOut])
async def list_fiscal_logs(
    company_id: str = Query(...),
    limit: int = Query(200, ge=1, le=500),
) -> list[LogFiscalOut]:
    await get_company_or_404(company_id)
    rows = await db.fiscal_logs.find({"company_id": company_id}).sort("created_at", -1).to_list(limit)
    return [LogFiscalOut(**serialize_doc(r)) for r in rows]


@api_router.post("/fiscal/nfse/homologacao/validar")
async def validar_homologacao(
    payload: HomologacaoValidationRequest,
    actor: dict[str, str] = Depends(require_roles("ADMIN")),
) -> dict[str, Any]:
    await get_company_or_404(payload.company_id)
    await db.companies.update_one(
        {"id": payload.company_id},
        {
            "$set": {
                "homologacao_validada": payload.aprovado,
                "homologacao_validada_por": actor["email"],
                "homologacao_validada_em": now_utc(),
            }
        },
    )
    return {"ok": True, "message": "Homologação marcada com sucesso."}


@api_router.post("/fiscal/nfse/ativar-producao")
async def ativar_producao(
    payload: ProductionActivationRequest,
    actor: dict[str, str] = Depends(require_roles("ADMIN")),
) -> dict[str, Any]:
    company = await get_company_or_404(payload.company_id)

    if payload.confirmation_text.strip() != "CONFIRMO EMISSÃO EM PRODUÇÃO":
        raise HTTPException(status_code=400, detail="Texto de confirmação inválido.")

    if not company.get("homologacao_validada"):
        raise HTTPException(status_code=400, detail="Homologação ainda não validada para esta empresa.")

    await db.companies.update_one(
        {"id": payload.company_id},
        {
            "$set": {
                "producao_ativada": True,
                "producao_ativada_por": actor["email"],
                "producao_ativada_em": now_utc(),
                "producao_ativada_ip": actor["ip"],
            }
        },
    )

    return {
        "ok": True,
        "message": "Produção ativada manualmente. Verifique validação fiscal com contador antes de emitir notas reais.",
    }


@api_router.get("/audit-logs", response_model=list[AuditLogOut])
async def list_audit_logs(
    company_id: str = Query(...),
    limit: int = Query(100, ge=1, le=500),
) -> list[AuditLogOut]:
    await get_company_or_404(company_id)
    rows = (
        await db.audit_logs.find({"company_id": company_id}).sort("created_at", -1).to_list(limit)
    )
    return [AuditLogOut(**serialize_doc(r)) for r in rows]


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_seed() -> None:
    await ensure_default_municipal_configs()


@app.on_event("shutdown")
async def shutdown_db_client() -> None:
    client.close()
