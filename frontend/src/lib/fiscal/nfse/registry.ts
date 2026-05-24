import type { ModoEmissaoNfse } from "./types";

export function getNfseProvider(params: {
  codigoMunicipio: string;
  modo: ModoEmissaoNfse;
}) {
  if (params.modo === "NACIONAL") return "NFSE_NACIONAL";

  switch (params.codigoMunicipio) {
    case "2611101":
      return "PETROLINA_EL";
    case "2918407":
      return "JUAZEIRO_WEBISS";
    default:
      throw new Error(`Município ${params.codigoMunicipio} não possui provider NFS-e configurado`);
  }
}
