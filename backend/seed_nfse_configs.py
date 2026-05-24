from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(Path('/app/backend/.env'))

MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

SEEDS = [
    {
        "codigo_municipio": "2611101",
        "municipio": "Petrolina",
        "uf": "PE",
        "provider": "PETROLINA_EL",
        "modo_padrao": "MUNICIPAL",
        "auth_mode": "LOGIN_SENHA",
        "endpoint_producao": "https://pe-petrolina-pm-nfs-backend.cloud.el.com.br:443/nfse/NfseWSService",
        "wsdl_producao": "https://pe-petrolina-pm-nfs-backend.cloud.el.com.br:443/nfse/NfseWSService?wsdl",
        "usa_certificado": False,
        "usa_login_senha": True,
        "certificado_obrigatorio": False,
        "ativo": True,
    },
    {
        "codigo_municipio": "2918407",
        "municipio": "Juazeiro",
        "uf": "BA",
        "provider": "JUAZEIRO_WEBISS",
        "modo_padrao": "MUNICIPAL",
        "auth_mode": "CERTIFICADO_E_LOGIN_SENHA",
        "endpoint_producao": "https://juazeiroba.webiss.com.br/ws/nfse.asmx",
        "wsdl_producao": "https://juazeiroba.webiss.com.br/ws/nfse.asmx?wsdl",
        "endpoint_homologacao": "https://homologacao.webiss.com.br/ws/nfse.asmx",
        "wsdl_homologacao": "https://homologacao.webiss.com.br/ws/nfse.asmx?wsdl",
        "usa_certificado": True,
        "usa_login_senha": True,
        "certificado_obrigatorio": True,
        "ativo": True,
    },
]


async def main() -> None:
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]

    for seed in SEEDS:
        await db.configuracao_nfse_municipal.update_one(
            {"codigo_municipio": seed["codigo_municipio"]},
            {"$set": seed},
            upsert=True,
        )
        print(f"Seed upsert: {seed['municipio']}/{seed['uf']}")

    client.close()
    print("Seed finalizada.")


if __name__ == '__main__':
    asyncio.run(main())
