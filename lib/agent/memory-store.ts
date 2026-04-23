const sessionMemory = new Map<string, Map<string, string>>();

export function storeMemory(sessionId: string, key: string, value: string) {
  const scoped = sessionMemory.get(sessionId) ?? new Map<string, string>();
  scoped.set(key.toLowerCase(), value);
  sessionMemory.set(sessionId, scoped);
  return `Stored memory for "${key}".`;
}

export function recallMemory(sessionId: string, query: string) {
  const scoped = sessionMemory.get(sessionId);
  if (!scoped) {
    return "No memory stored for this session yet.";
  }

  const normalized = query.toLowerCase();
  const matches = [...scoped.entries()].filter(([key, value]) => {
    return key.includes(normalized) || value.toLowerCase().includes(normalized);
  });

  if (matches.length === 0) {
    return "No relevant memory found.";
  }

  return matches
    .slice(0, 6)
    .map(([key, value]) => `${key}: ${value}`)
    .join("\n");
}
