export function buildRpsXml(input: Record<string, unknown>) {
  return `<RPS><Payload>${JSON.stringify(input)}</Payload></RPS>`;
}
