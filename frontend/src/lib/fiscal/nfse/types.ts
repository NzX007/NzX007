export type NfseAuthMode =
  | "LOGIN_SENHA"
  | "CERTIFICADO_DIGITAL"
  | "CERTIFICADO_E_LOGIN_SENHA"
  | "GOVBR_MANUAL";

export type ModoEmissaoNfse = "NACIONAL" | "MUNICIPAL";

export type NfseProviderName = "NFSE_NACIONAL" | "PETROLINA_EL" | "JUAZEIRO_WEBISS";

export type NfseStatus =
  | "RASCUNHO"
  | "VALIDANDO"
  | "PENDENTE_ENVIO"
  | "ENVIADA"
  | "AUTORIZADA"
  | "REJEITADA"
  | "CANCELADA"
  | "ERRO"
  | "PROCESSANDO";

export interface EmitirNfseInput {
  companyId: string;
  modoEmissao: ModoEmissaoNfse;
  codigoMunicipio: string;
  ambiente: "HOMOLOGACAO" | "PRODUCAO";
  tomadorNome: string;
  tomadorDocumento: string;
  codigoServicoMunicipal: string;
  discriminacaoServico: string;
  valorServico: number;
  aliquotaIss: number;
  numeroRps: string;
  serieRps: string;
}

export interface EmitirNfseResult {
  sucesso: boolean;
  status: NfseStatus;
  provider: NfseProviderName;
  mensagem: string;
  protocolo?: string;
  chaveNfse?: string;
  xmlEnvio?: string;
  xmlRetorno?: string;
}
