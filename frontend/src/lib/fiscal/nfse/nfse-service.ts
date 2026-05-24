import type { EmitirNfseInput } from "./types";

export async function emitirNfse(input: EmitirNfseInput) {
  const res = await fetch("/api/fiscal/nfse/emitir", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });

  if (!res.ok) throw new Error("Falha ao emitir NFS-e");
  return res.json();
}
