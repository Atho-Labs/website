// Local previews use a private SSH tunnel. No credentials belong here.
const localPreview = typeof location !== "undefined" && ["127.0.0.1", "localhost"].includes(location.hostname);
const selectedNetwork = typeof location !== "undefined" && new URLSearchParams(location.search).get("network") === "mainnet" ? "mainnet" : "testnet";
export const explorerConfig = Object.freeze({
  available: selectedNetwork === "testnet",
  label: selectedNetwork === "testnet" ? "Testnet" : "Mainnet",
  apiBase: selectedNetwork === "testnet" ? (localPreview ? "http://127.0.0.1:8090" : "https://74-208-219-116.sslip.io") : null,
  network: selectedNetwork,
  networkId: selectedNetwork === "testnet" ? "atho-testnet" : "atho-mainnet",
  genesisHash: selectedNetwork === "testnet" ? "00006f7abea3c676bff95b632e00dc0c4a4a2d1ba9339e54b288b650ffcd4cbec7ea46c09ec3331c35070eede5750786" : null,
  refreshMs: 8000,
});
