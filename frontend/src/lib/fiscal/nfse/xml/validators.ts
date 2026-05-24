export function validateFiscalPayload(payload: Record<string, unknown>) {
  if (!payload) throw new Error("Payload fiscal inválido");
  return true;
}
