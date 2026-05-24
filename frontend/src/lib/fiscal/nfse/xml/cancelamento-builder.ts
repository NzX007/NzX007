export function buildCancelamentoXml(input: Record<string, unknown>) {
  return `<Cancelamento><Payload>${JSON.stringify(input)}</Payload></Cancelamento>`;
}
