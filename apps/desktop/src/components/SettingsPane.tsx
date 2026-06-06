import { RotateCw } from "lucide-react";
import { type ApiProviders } from "../api";

export function SettingsPane({
  providers,
  onChange,
  onSave,
}: {
  providers: ApiProviders | null;
  onChange: (providers: ApiProviders) => void;
  onSave: () => void;
}) {
  if (!providers) {
    return <div className="loading"><RotateCw size={18} /> 加载</div>;
  }
  const currentProviders = providers;
  function update(section: keyof ApiProviders, key: keyof ApiProviders[keyof ApiProviders], value: string) {
    onChange({
      ...currentProviders,
      [section]: {
        ...currentProviders[section],
        [key]: value,
      },
    });
  }
  return (
    <div className="settings-pane">
      <div className="section-title">设置</div>
      {(["translation_api", "qa_api"] as const).map((section) => (
        <section key={section} className="settings-section">
          <div className="sub-title">{section}</div>
          <label>
            Provider
            <input value={providers[section].provider} onChange={(event) => update(section, "provider", event.target.value)} />
          </label>
          <label>
            Base URL
            <input value={providers[section].base_url} onChange={(event) => update(section, "base_url", event.target.value)} />
          </label>
          <label>
            Model
            <input value={providers[section].model} onChange={(event) => update(section, "model", event.target.value)} />
          </label>
          <label>
            API Key
            <input
              type="password"
              value={providers[section].api_key ?? ""}
              placeholder={providers[section].api_key_masked ?? ""}
              onChange={(event) => update(section, "api_key", event.target.value)}
            />
          </label>
        </section>
      ))}
      <button className="tool-button primary" onClick={onSave}>
        保存
      </button>
    </div>
  );
}
