from __future__ import annotations

from datetime import datetime, timezone

from fiscal.nfse.types import EmitirNfseInput


def build_rps_xml(input_data: EmitirNfseInput) -> str:
    issue_date = datetime.now(timezone.utc).isoformat()
    rps_id = f"R{input_data.numero_rps}"
    return f"""<EnviarLoteRpsEnvio xmlns=\"http://www.abrasf.org.br/nfse.xsd\">
  <LoteRps Id=\"L{input_data.nota_id}\" versao=\"2.03\">
    <NumeroLote>{input_data.numero_rps}</NumeroLote>
    <QuantidadeRps>1</QuantidadeRps>
    <ListaRps>
      <Rps>
        <InfDeclaracaoPrestacaoServico Id=\"{rps_id}\">
          <Rps>
            <IdentificacaoRps>
              <Numero>{input_data.numero_rps}</Numero>
              <Serie>{input_data.serie_rps}</Serie>
              <Tipo>1</Tipo>
            </IdentificacaoRps>
            <DataEmissao>{issue_date}</DataEmissao>
            <Status>1</Status>
          </Rps>
          <Servico>
            <Valores>
              <ValorServicos>{input_data.servico.valor_servico:.2f}</ValorServicos>
              <Aliquota>{input_data.servico.aliquota_iss / 100:.4f}</Aliquota>
            </Valores>
            <ItemListaServico>{input_data.servico.codigo_servico_municipal}</ItemListaServico>
            <Discriminacao>{input_data.servico.discriminacao}</Discriminacao>
            <CodigoMunicipio>{input_data.codigo_municipio}</CodigoMunicipio>
          </Servico>
          <Tomador>
            <IdentificacaoTomador>
              <CpfCnpj>
                <Cpf>{input_data.tomador.documento}</Cpf>
              </CpfCnpj>
            </IdentificacaoTomador>
            <RazaoSocial>{input_data.tomador.nome}</RazaoSocial>
          </Tomador>
          <OptanteSimplesNacional>{1 if input_data.optante_simples_nacional else 2}</OptanteSimplesNacional>
          <IncentivadorCultural>{1 if input_data.incentivador_cultural else 2}</IncentivadorCultural>
        </InfDeclaracaoPrestacaoServico>
      </Rps>
    </ListaRps>
  </LoteRps>
</EnviarLoteRpsEnvio>"""
