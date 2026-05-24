from __future__ import annotations

from datetime import datetime, timezone

from fiscal.nfse.types import EmitirNfseInput


def build_dps_xml(input_data: EmitirNfseInput) -> str:
    now = datetime.now(timezone.utc).isoformat()
    return f"""<DPS>
  <IdentificacaoDPS>
    <Id>{input_data.nota_id}</Id>
    <NumeroRps>{input_data.numero_rps}</NumeroRps>
    <SerieRps>{input_data.serie_rps}</SerieRps>
    <DataEmissao>{now}</DataEmissao>
  </IdentificacaoDPS>
  <Prestacao>
    <MunicipioPrestacao>{input_data.codigo_municipio}</MunicipioPrestacao>
    <Tomador>
      <Nome>{input_data.tomador.nome}</Nome>
      <Documento>{input_data.tomador.documento}</Documento>
      <Municipio>{input_data.tomador.municipio_codigo}</Municipio>
      <UF>{input_data.tomador.uf}</UF>
    </Tomador>
    <Servico>
      <CodigoServico>{input_data.servico.codigo_servico_municipal}</CodigoServico>
      <CodigoLC116>{input_data.servico.codigo_lc_116 or ''}</CodigoLC116>
      <Discriminacao>{input_data.servico.discriminacao}</Discriminacao>
      <ValorServico>{input_data.servico.valor_servico:.2f}</ValorServico>
      <AliquotaISS>{input_data.servico.aliquota_iss:.2f}</AliquotaISS>
      <ISSRetido>{'1' if input_data.servico.iss_retido else '2'}</ISSRetido>
    </Servico>
  </Prestacao>
</DPS>"""
