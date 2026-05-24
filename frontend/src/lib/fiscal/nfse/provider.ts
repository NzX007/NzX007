import type { EmitirNfseInput, EmitirNfseResult, NfseAuthMode } from "./types";

export interface NfseProvider {
  providerName: string;
  codigoMunicipio: string;
  authMode: NfseAuthMode;

  emitir(input: EmitirNfseInput): Promise<EmitirNfseResult>;
  consultar(input: { notaId: string }): Promise<unknown>;
  cancelar(input: { notaId: string; motivo: string }): Promise<unknown>;
  substituir?(input: { notaId: string; motivo: string }): Promise<unknown>;
  testarConexao?(): Promise<unknown>;
}
