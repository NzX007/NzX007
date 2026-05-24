from __future__ import annotations

from abc import ABC, abstractmethod

from fiscal.nfse.types import (
    CancelarNfseInput,
    CancelarNfseResult,
    ConsultarNfseInput,
    ConsultarNfseResult,
    EmitirNfseInput,
    EmitirNfseResult,
    TestarConexaoResult,
)


class NfseProvider(ABC):
    provider_name: str
    codigo_municipio: str
    auth_mode: str

    @abstractmethod
    async def emitir(self, input_data: EmitirNfseInput) -> EmitirNfseResult:
        raise NotImplementedError

    @abstractmethod
    async def consultar(self, input_data: ConsultarNfseInput) -> ConsultarNfseResult:
        raise NotImplementedError

    @abstractmethod
    async def cancelar(self, input_data: CancelarNfseInput) -> CancelarNfseResult:
        raise NotImplementedError

    async def substituir(self, input_data: EmitirNfseInput) -> EmitirNfseResult:
        raise NotImplementedError("Substituição não implementada para este provider")

    async def testar_conexao(self) -> TestarConexaoResult:
        raise NotImplementedError("Teste de conexão não implementado para este provider")
