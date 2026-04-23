"use client";

import { X } from "lucide-react";
import { SessionSettings } from "@/lib/types";

export function SettingsModal({
  open,
  settings,
  voices,
  onChange,
  onClose
}: {
  open: boolean;
  settings: SessionSettings;
  voices: SpeechSynthesisVoice[];
  onChange: (settings: SessionSettings) => void;
  onClose: () => void;
}) {
  if (!open) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4">
      <div className="glass panel-border w-full max-w-2xl rounded-3xl p-6 shadow-glow">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <div className="text-xs uppercase tracking-[0.22em] text-cyan-200/70">Settings</div>
            <div className="text-2xl font-semibold">Spidy preferences</div>
          </div>
          <button
            onClick={onClose}
            className="rounded-2xl border border-white/10 bg-white/[0.05] p-2 transition hover:bg-white/[0.09]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          <label className="space-y-2 text-sm md:col-span-2">
            <span className="text-slate-300">OpenAI-compatible API key</span>
            <input
              type="password"
              value={settings.apiKey}
              onChange={(event) => onChange({ ...settings, apiKey: event.target.value })}
              placeholder="Optional: paste your own key for this browser session"
              className="w-full rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 outline-none focus:border-cyan-300/30"
            />
          </label>
          <label className="space-y-2 text-sm md:col-span-2">
            <span className="text-slate-300">Provider base URL</span>
            <input
              value={settings.baseUrl}
              onChange={(event) => onChange({ ...settings, baseUrl: event.target.value })}
              placeholder="https://api.openai.com/v1"
              className="w-full rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 outline-none focus:border-cyan-300/30"
            />
          </label>
          <label className="space-y-2 text-sm">
            <span className="text-slate-300">Model</span>
            <input
              value={settings.model}
              onChange={(event) => onChange({ ...settings, model: event.target.value })}
              className="w-full rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 outline-none focus:border-cyan-300/30"
            />
          </label>
          <label className="space-y-2 text-sm">
            <span className="text-slate-300">Temperature</span>
            <input
              type="number"
              min="0"
              max="1"
              step="0.1"
              value={settings.temperature}
              onChange={(event) =>
                onChange({ ...settings, temperature: Number(event.target.value) || 0 })
              }
              className="w-full rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 outline-none focus:border-cyan-300/30"
            />
          </label>
          <label className="space-y-2 text-sm">
            <span className="text-slate-300">Voice</span>
            <select
              value={settings.voiceName}
              onChange={(event) => onChange({ ...settings, voiceName: event.target.value })}
              className="w-full rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 outline-none focus:border-cyan-300/30"
            >
              <option value="">Browser default</option>
              {voices.map((voice) => (
                <option key={voice.name} value={voice.name}>
                  {voice.name}
                </option>
              ))}
            </select>
          </label>
          <div className="space-y-3 rounded-2xl border border-white/10 bg-slate-950/30 p-4">
            <label className="flex items-center justify-between gap-3 text-sm">
              <span>Auto listen mode</span>
              <input
                type="checkbox"
                checked={settings.autoListen}
                onChange={(event) => onChange({ ...settings, autoListen: event.target.checked })}
              />
            </label>
            <label className="flex items-center justify-between gap-3 text-sm">
              <span>Auto-play voice</span>
              <input
                type="checkbox"
                checked={settings.autoPlayVoice}
                onChange={(event) => onChange({ ...settings, autoPlayVoice: event.target.checked })}
              />
            </label>
            <label className="flex items-center justify-between gap-3 text-sm">
              <span>Debug mode</span>
              <input
                type="checkbox"
                checked={settings.debugMode}
                onChange={(event) => onChange({ ...settings, debugMode: event.target.checked })}
              />
            </label>
            <label className="flex items-center justify-between gap-3 text-sm">
              <span>Mute assistant voice</span>
              <input
                type="checkbox"
                checked={settings.assistantMuted}
                onChange={(event) => onChange({ ...settings, assistantMuted: event.target.checked })}
              />
            </label>
          </div>
        </div>

        <p className="mt-5 text-sm leading-6 text-slate-400">
          API keys entered here stay in this browser via local session storage. If left empty, Spidy uses the
          server-side environment key when one is configured.
        </p>
      </div>
    </div>
  );
}
