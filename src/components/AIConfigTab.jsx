import { useEffect, useState } from "react";
import { AlertCircle, Check, Loader2, Trash2 } from "lucide-react";
import { useAdminStore } from "../lib/adminStore.js";

function ProviderCard({ provider, onChange }) {
  const aiRequest = useAdminStore((s) => s.aiRequest);
  const [apiKey, setApiKey] = useState("");
  const [allowPaid, setAllowPaid] = useState(provider.allowPaid);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const run = async (request) => {
    setBusy(true);
    setError("");
    try {
      await request();
      setApiKey("");
      await onChange();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const save = (e) => {
    e.preventDefault();
    run(() =>
      aiRequest(`/providers/${provider.id}`, { method: "PUT", body: JSON.stringify({ apiKey, allowPaid }) })
    );
  };

  return (
    <form onSubmit={save} className="admin-blog-card">
      <div className="admin-blog-card-body flex flex-col gap-3">
        <div className="flex items-center gap-3">
          <img src={provider.iconUrl} alt="" width="28" height="28" />
          <h4 className="m-0">{provider.name}</h4>
          {provider.configured && <Check size={16} className="ml-auto text-green-400" aria-label="Configured" />}
        </div>

        {provider.configured && (
          <div className="flex items-center gap-2 text-sm">
            {provider.modelIconUrl && <img src={provider.modelIconUrl} alt="" width="20" height="20" />}
            <span className="break-all font-mono">{provider.model}</span>
          </div>
        )}
        {provider.fallbacks?.length > 0 && (
          <div className="text-xs text-neutral-400">
            <p className="mb-1">Falls back to:</p>
            <ol className="m-0 flex list-none flex-col gap-1 p-0">
              {provider.fallbacks.map(({ model, iconUrl }) => (
                <li key={model} className="flex items-center gap-2">
                  {iconUrl && <img src={iconUrl} alt="" width="14" height="14" />}
                  <span className="break-all font-mono">{model}</span>
                </li>
              ))}
            </ol>
          </div>
        )}
        {provider.configured && (
          <p className="text-xs text-neutral-400">
            Best of {provider.modelCount} usable models · key ends {provider.keyHint}
          </p>
        )}

        <input
          type="password"
          autoComplete="off"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder={provider.configured ? "Paste a new key to replace it" : "Paste API key"}
          aria-label={`${provider.name} API key`}
          className="admin-input"
        />
        {provider.id === "openrouter" && (
          <label className="flex items-center gap-2 text-xs text-neutral-400">
            <input type="checkbox" checked={allowPaid} onChange={(e) => setAllowPaid(e.target.checked)} />
            Allow paid models (uses your OpenRouter credits)
          </label>
        )}
        {error && (
          <p className="flex items-center gap-2 text-sm text-red-400">
            <AlertCircle size={14} /> {error}
          </p>
        )}

        <div className="flex items-center gap-2">
          <button type="submit" className="admin-primary-btn" disabled={busy || !(apiKey.trim() || provider.configured)}>
            {busy && <Loader2 size={14} className="animate-spin" />}
            {busy ? "Testing models…" : apiKey.trim() || !provider.configured ? "Save key" : "Re-select model"}
          </button>
          {provider.configured && (
            <button
              type="button"
              className="admin-icon-btn admin-icon-btn--danger ml-auto"
              title={`Remove ${provider.name} key`}
              disabled={busy}
              onClick={() => run(() => aiRequest(`/providers/${provider.id}`, { method: "DELETE" }))}
            >
              <Trash2 size={16} />
            </button>
          )}
        </div>
      </div>
    </form>
  );
}

export default function AIConfigTab() {
  const aiRequest = useAdminStore((s) => s.aiRequest);
  const [providers, setProviders] = useState([]);
  const [error, setError] = useState("");

  const load = () =>
    aiRequest("/providers")
      .then(setProviders)
      .catch((err) => setError(err.message));

  useEffect(() => {
    load();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="admin-panel">
      <div className="admin-panel-header">
        <div>
          <h2>AI Configuration</h2>
          <p className="admin-search-status">
            Magic writes project text with the strongest configured model and falls back to the others.
          </p>
        </div>
      </div>
      {error && <div className="admin-error-banner">{error}</div>}
      <div className="admin-card-grid">
        {providers.map((provider) => (
          <ProviderCard key={provider.id} provider={provider} onChange={load} />
        ))}
      </div>
    </div>
  );
}
