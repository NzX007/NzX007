export function buildDpsXml(input: Record<string, unknown>) {
  return `<DPS><Payload>${JSON.stringify(input)}</Payload></DPS>`;
}
