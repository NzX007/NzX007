from __future__ import annotations

from fiscal.nfse.errors import FiscalIntegrationError
from fiscal.nfse.provider import NfseProvider
from fiscal.nfse.providers.juazeiro_webiss import JuazeiroWebissProvider
from fiscal.nfse.providers.nfse_nacional import NfseNacionalProvider
from fiscal.nfse.providers.petrolina_el import PetrolinaElProvider
from fiscal.nfse.types import ModoEmissaoNfse


def get_nfse_provider(*, codigo_municipio: str, modo: ModoEmissaoNfse) -> NfseProvider:
    if modo == ModoEmissaoNfse.NACIONAL:
        return NfseNacionalProvider(codigo_municipio=codigo_municipio)

    if codigo_municipio == "2611101":
        return PetrolinaElProvider(codigo_municipio=codigo_municipio)

    if codigo_municipio == "2918407":
        return JuazeiroWebissProvider(codigo_municipio=codigo_municipio)

    raise FiscalIntegrationError(
        f"Município {codigo_municipio} não possui provider NFS-e configurado",
        code="PROVIDER_NOT_FOUND",
        details={"codigo_municipio": codigo_municipio, "modo": modo.value},
    )
