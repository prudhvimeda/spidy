const bucket = new Map<string, number[]>();

export function limitRequest(key: string, max = 20, windowMs = 60_000) {
  const now = Date.now();
  const recent = (bucket.get(key) ?? []).filter((value) => now - value < windowMs);
  recent.push(now);
  bucket.set(key, recent);
  return recent.length <= max;
}
