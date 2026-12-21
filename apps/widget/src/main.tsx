/**
 * SmartFit storefront widget — WG-01 (loader), WG-02 (18+ gate and consent), WG-03 (fit profile), WG-04 (camera scan).
 * NFR-05: if the store is busy (429), the button waits for Retry-After and tries once more.
 * WG-05: English or Urdu; data-lang="ur" on the script tag makes Urdu the store's default.
 * WG-06: within one visit, other product pages of the store show the shopper's size straight away.
 * Embedded with: <script async src="https://<service>/widget.js" data-key="pk_test_…"></script>
 */
import { render } from "preact";
import { useState } from "preact/hooks";
import { startLang, type Lang } from "./i18n";
import { ApiError, createApi } from "./api";
import { CSS } from "./styles";
import { Widget } from "./Widget";

let current: Lang = "en"; // read by the API client for Accept-Language

function App(props: Omit<Parameters<typeof Widget>[0], "lang" | "onLang">) {
  const [lang, setLang] = useState<Lang>(current);
  return <Widget {...props} lang={lang} onLang={(l) => { current = l; setLang(l); }} />;
}

function boot(script: HTMLScriptElement | null, retried = false) {
  const key = script?.dataset.key ?? "";
  const base = script?.src ? new URL(script.src).origin : location.origin;
  current = startLang(script?.dataset.lang);
  const api = createApi(base, key, () => current);

  // DT3: the button is only rendered when the key is valid and this page's origin is allow-listed.
  api.config().then((cfg) => {
    const slot = document.querySelector<HTMLElement>("[data-smartfit-button]");
    const host = document.createElement("div");
    host.setAttribute("data-smartfit", "");
    (slot ?? document.body).appendChild(host);
    const root = host.attachShadow({ mode: "closed" });
    const style = document.createElement("style");
    style.textContent = CSS;
    root.appendChild(style);
    const mount = document.createElement("div");
    mount.className = "sf";
    root.appendChild(mount);
    // Optional data-chart="<size chart id>" picks the chart for this product page (BM-02).
    render(<App api={api} base={base} storeKey={key} storeName={cfg.store_name} policyVersion={cfg.policy_version} floating={!slot}
      chartId={script?.dataset.chart || undefined} />, mount);
  }).catch((err) => {
    if (err instanceof ApiError && err.status === 429 && !retried) {
      setTimeout(() => boot(script, true), Math.min(err.retryAfter || 5, 60) * 1000);
      return;
    }
    console.warn("[SmartFit] widget not loaded:", err?.message ?? err);
  });
}

boot(document.currentScript as HTMLScriptElement | null);
