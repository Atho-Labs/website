import {MAINNET_GENESIS, MAINNET_API_ORIGINS} from './mainnet-network.mjs';
// Local previews use a private SSH tunnel. No credentials belong here.
const localPreview = typeof location !== "undefined" && ["127.0.0.1", "localhost"].includes(location.hostname);
const selectedNetwork = typeof location !== "undefined" && new URLSearchParams(location.search).get("network") === "testnet" ? "testnet" : "mainnet";
export const explorerConfig = Object.freeze({
  available: selectedNetwork === "mainnet",
  label: selectedNetwork === "testnet" ? "Testnet" : "Mainnet",
  apiBase: localPreview ? "http://127.0.0.1:8090" : MAINNET_API_ORIGINS[0],
  apiBases: localPreview ? ["http://127.0.0.1:8090"] : MAINNET_API_ORIGINS,
  network: selectedNetwork,
  networkId: selectedNetwork === "testnet" ? "atho-testnet" : "atho-mainnet",
  genesisHash: selectedNetwork === "mainnet" ? MAINNET_GENESIS : null,
  refreshMs: 8000,
});
