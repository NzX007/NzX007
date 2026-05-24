from __future__ import annotations

from fiscal.nfse.errors import FiscalIntegrationError
from fiscal.nfse.types import EmitirNfseInput


def validate_emitir_input(input_data: EmitirNfseInput) -> None:
    missing = []
    if not input_data.tomador.documento:
        missing.append("tomador.documento")
    if not input_data.servico.codigo_servico_municipal:
        missing.append("servico.codigo_servico_municipal")
    if input_data.servico.valor_servico <= 0:
        missing.append("servico.valor_servico>0")

    if missing:
        raise FiscalIntegrationError(
            "Payload fiscal incompleto para emissão.",
            code="VALIDATION_ERROR",
            details={"missing": missing},
        )
