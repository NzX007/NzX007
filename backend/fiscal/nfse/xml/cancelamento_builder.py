from __future__ import annotations


def build_cancelamento_xml(chave_nfse: str, motivo: str) -> str:
    return f"""<CancelarNfseEnvio xmlns=\"http://www.abrasf.org.br/nfse.xsd\">
  <Pedido>
    <InfPedidoCancelamento Id=\"CANCEL-{chave_nfse}\">
      <IdentificacaoNfse>
        <CodigoMunicipio>{chave_nfse[:7] if len(chave_nfse) >= 7 else ''}</CodigoMunicipio>
      </IdentificacaoNfse>
      <CodigoCancelamento>1</CodigoCancelamento>
      <MotivoCancelamento>{motivo}</MotivoCancelamento>
    </InfPedidoCancelamento>
  </Pedido>
</CancelarNfseEnvio>"""
