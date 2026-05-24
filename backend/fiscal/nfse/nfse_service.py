from __future__ import annotations

from fiscal.nfse.registry import get_nfse_provider
from fiscal.nfse.types import (
    CancelarNfseInput,
    CancelarNfseResult,
    ConsultarNfseInput,
    ConsultarNfseResult,
    EmitirNfseInput,
    EmitirNfseResult,
    ModoEmissaoNfse,
)


class NfseService:
    async def emitir(self, input_data: EmitirNfseInput) -> EmitirNfseResult:
        provider = get_nfse_provider(
            codigo_municipio=input_data.codigo_municipio,
            modo=ModoEmissaoNfse(input_data.modo_emissao),
        )
        return await provider.emitir(input_data)

    async def consultar(self, input_data: ConsultarNfseInput, *,
                        codigo_municipio: str, modo: ModoEmissaoNfse) -> ConsultarNfseResult:
        provider = get_nfse_provider(codigo_municipio=codigo_municipio, modo=modo)
        return await provider.consultar(input_data)

    async def cancelar(self, input_data: CancelarNfseInput, *,
                       codigo_municipio: str, modo: ModoEmissaoNfse) -> CancelarNfseResult:
        provider = get_nfse_provider(codigo_municipio=codigo_municipio, modo=modo)
        return await provider.cancelar(input_data)
