from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import (
    APIRouter,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient

from models import (
    AuditLogOut,
    CompanyCreate,
    CompanyOut,
    CustomerCreate,
    CustomerOut,
    JuazeiroConfigUpsert,
    NacionalConfigUpsert,
    NfseActionRequest,
    NfseActionResult,
    PetrolinaConfigUpsert,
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

app = FastAPI(title="ERP Brasil Fiscal API", version="1.0.0")
api_router = APIRouter(prefix="/api")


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
        "created_at": datetime.now(timezone.utc),
    }
    await db.audit_logs.insert_one(doc)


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
        "created_at": datetime.now(timezone.utc),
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
        "created_at": datetime.now(timezone.utc),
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
        "created_at": datetime.now(timezone.utc),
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


@api_router.put("/nfse/petrolina/config")
async def upsert_petrolina_config(payload: PetrolinaConfigUpsert) -> dict[str, Any]:
    await get_company_or_404(payload.company_id)
    await db.nfse_provider_configs.update_one(
        {"company_id": payload.company_id, "provider": "petrolina"},
        {
            "$set": {
                "company_id": payload.company_id,
                "provider": "petrolina",
                "login_municipal": payload.login_municipal,
                "senha_municipal_encrypted": encrypt_text(payload.senha_municipal),
                "login_endpoint": payload.login_endpoint,
                "updated_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    return {"ok": True, "message": "Configuração Petrolina salva com sucesso."}


@api_router.put("/nfse/juazeiro/config")
async def upsert_juazeiro_config(payload: JuazeiroConfigUpsert) -> dict[str, Any]:
    await get_company_or_404(payload.company_id)
    await db.nfse_provider_configs.update_one(
        {"company_id": payload.company_id, "provider": "juazeiro_webiss"},
        {
            "$set": {
                "company_id": payload.company_id,
                "provider": "juazeiro_webiss",
                "login_municipal": payload.login_municipal,
                "senha_municipal_encrypted": encrypt_text(payload.senha_municipal),
                "certificate_id": payload.certificate_id,
                "updated_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    return {"ok": True, "message": "Configuração Juazeiro/WebISS salva com sucesso."}


@api_router.put("/nfse/nacional/config")
async def upsert_nacional_config(payload: NacionalConfigUpsert) -> dict[str, Any]:
    await get_company_or_404(payload.company_id)
    await db.nfse_provider_configs.update_one(
        {"company_id": payload.company_id, "provider": "emissor_nacional"},
        {
            "$set": {
                "company_id": payload.company_id,
                "provider": "emissor_nacional",
                "environment": payload.environment.value,
                "certificate_id": payload.certificate_id,
                "updated_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    return {"ok": True, "message": "Configuração Emissor Nacional salva com sucesso."}


@api_router.get("/nfse/config/{company_id}")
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
                "login_endpoint": row.get("login_endpoint"),
            }
        elif provider == "juazeiro_webiss":
            mapped[provider] = {
                "login_municipal": row.get("login_municipal", ""),
                "has_senha_municipal": bool(row.get("senha_municipal_encrypted")),
                "certificate_id": row.get("certificate_id"),
            }
        elif provider == "emissor_nacional":
            mapped[provider] = {
                "environment": row.get("environment", "producao_restrita"),
                "certificate_id": row.get("certificate_id"),
            }

    return mapped


@api_router.post("/nfse/certificates/upload")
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
        "created_at": datetime.now(timezone.utc),
    }
    await db.certificates.insert_one(cert_doc)

    return {
        "ok": True,
        "certificate_id": cert_id,
        "message": "Certificado A1 validado e armazenado com segurança.",
        "validation": validation.get("details", {}),
    }


@api_router.post("/nfse/petrolina/test-connection", response_model=NfseActionResult)
async def petrolina_test_connection(payload: NfseActionRequest) -> NfseActionResult:
    config = await get_provider_config(payload.company_id, "petrolina")
    if not config:
        raise HTTPException(status_code=400, detail="Configuração de Petrolina não encontrada.")

    senha = decrypt_text(config["senha_municipal_encrypted"])
    output = await test_petrolina_connection(
        login_municipal=config.get("login_municipal"),
        senha_municipal=senha,
        login_endpoint=config.get("login_endpoint") or os.getenv("PETROLINA_LOGIN_ENDPOINT"),
    )
    result = build_result("petrolina", "testar_conexao", output)
    await add_audit_log(payload.company_id, "petrolina", "testar_conexao", result, payload.model_dump())
    return result


@api_router.post("/nfse/juazeiro/test-certificate", response_model=NfseActionResult)
async def juazeiro_test_certificate(payload: NfseActionRequest) -> NfseActionResult:
    config = await get_provider_config(payload.company_id, "juazeiro_webiss")
    if not config:
        raise HTTPException(status_code=400, detail="Configuração Juazeiro/WebISS não encontrada.")

    cert_doc = None
    cert_bytes = None
    cert_password = payload.certificate_password

    if config.get("certificate_id"):
        cert_doc = await get_certificate_doc(config["certificate_id"])
        if cert_doc:
            cert_bytes = decrypt_bytes(cert_doc["encrypted_content"])
            if not cert_password and cert_doc.get("encrypted_password"):
                cert_password = decrypt_text(cert_doc["encrypted_password"])

    output = await test_juazeiro_certificate(cert_bytes, cert_password)
    result = build_result("juazeiro_webiss", "testar_certificado", output)
    await add_audit_log(
        payload.company_id,
        "juazeiro_webiss",
        "testar_certificado",
        result,
        payload.model_dump(),
    )
    return result


@api_router.post("/nfse/juazeiro/test-webiss-login", response_model=NfseActionResult)
async def juazeiro_test_webiss_login(payload: NfseActionRequest) -> NfseActionResult:
    config = await get_provider_config(payload.company_id, "juazeiro_webiss")
    if not config:
        raise HTTPException(status_code=400, detail="Configuração Juazeiro/WebISS não encontrada.")

    senha = decrypt_text(config["senha_municipal_encrypted"])
    output = await test_juazeiro_webiss_login(config.get("login_municipal"), senha)
    result = build_result("juazeiro_webiss", "testar_login_webiss", output)
    await add_audit_log(
        payload.company_id,
        "juazeiro_webiss",
        "testar_login_webiss",
        result,
        payload.model_dump(),
    )
    return result


@api_router.post("/nfse/juazeiro/test-homolog-issue", response_model=NfseActionResult)
async def juazeiro_test_homolog_issue(payload: NfseActionRequest) -> NfseActionResult:
    config = await get_provider_config(payload.company_id, "juazeiro_webiss")
    if not config:
        raise HTTPException(status_code=400, detail="Configuração Juazeiro/WebISS não encontrada.")

    cert_doc = None
    cert_bytes = None
    cert_password = payload.certificate_password

    if config.get("certificate_id"):
        cert_doc = await get_certificate_doc(config["certificate_id"])
        if cert_doc:
            cert_bytes = decrypt_bytes(cert_doc["encrypted_content"])
            if not cert_password and cert_doc.get("encrypted_password"):
                cert_password = decrypt_text(cert_doc["encrypted_password"])

    senha = decrypt_text(config["senha_municipal_encrypted"])
    output = await test_juazeiro_homolog_issue(
        cert_bytes,
        cert_password,
        config.get("login_municipal"),
        senha,
    )
    result = build_result("juazeiro_webiss", "testar_emissao_homologacao", output)
    await add_audit_log(
        payload.company_id,
        "juazeiro_webiss",
        "testar_emissao_homologacao",
        result,
        payload.model_dump(),
    )
    return result


@api_router.post("/nfse/nacional/test-certificate", response_model=NfseActionResult)
async def nacional_test_certificate(payload: NfseActionRequest) -> NfseActionResult:
    config = await get_provider_config(payload.company_id, "emissor_nacional")
    if not config:
        raise HTTPException(status_code=400, detail="Configuração Emissor Nacional não encontrada.")

    cert_doc = None
    cert_bytes = None
    cert_password = payload.certificate_password

    if config.get("certificate_id"):
        cert_doc = await get_certificate_doc(config["certificate_id"])
        if cert_doc:
            cert_bytes = decrypt_bytes(cert_doc["encrypted_content"])
            if not cert_password and cert_doc.get("encrypted_password"):
                cert_password = decrypt_text(cert_doc["encrypted_password"])

    output = await test_nacional_certificate(
        cert_bytes,
        cert_password,
        environment=config.get("environment", "producao_restrita"),
    )
    result = build_result("emissor_nacional", "testar_certificado", output)
    await add_audit_log(
        payload.company_id,
        "emissor_nacional",
        "testar_certificado",
        result,
        payload.model_dump(),
    )
    return result


@api_router.get("/nfse/nacional/municipal-params", response_model=NfseActionResult)
async def nacional_municipal_params(
    company_id: str = Query(...),
    city: str = Query(...),
    environment: str = Query("producao_restrita"),
) -> NfseActionResult:
    await get_company_or_404(company_id)

    output = await consult_nacional_municipal_params(city, environment)
    result = build_result("emissor_nacional", "consultar_parametros_municipais", output)
    await add_audit_log(
        company_id,
        "emissor_nacional",
        "consultar_parametros_municipais",
        result,
        {"city": city, "environment": environment},
    )
    return result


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


@app.on_event("shutdown")
async def shutdown_db_client() -> None:
    client.close()
