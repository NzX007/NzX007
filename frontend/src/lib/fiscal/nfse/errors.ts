export class NfseProviderError extends Error {
  constructor(message: string, public details?: unknown) {
    super(message);
    this.name = "NfseProviderError";
  }
}
