function sanitizeQuery(value: string) {
  return value.replace(/[^\w\s\-.:/?&=]/g, " ").trim().slice(0, 200);
}

function sanitizeUrl(value: string) {
  if (!/^https?:\/\//i.test(value)) {
    throw new Error("Only http and https URLs are allowed.");
  }
  return value.slice(0, 500);
}

export async function webSearch(query: string) {
  const clean = sanitizeQuery(query);
  if (!clean) {
    throw new Error("Search query is empty.");
  }

  const seed = clean.toLowerCase().split(/\s+/).slice(0, 5).join(" ");
  return [
    {
      title: `Spidy Research Snapshot: ${clean}`,
      url: `https://search.local/results?q=${encodeURIComponent(clean)}`,
      snippet: `Synthetic search result for "${seed}" with an architecture-friendly placeholder adapter. Swap this with a real web API provider.`
    },
    {
      title: "Open research adapter",
      url: "https://search.local/providers",
      snippet: "The tool layer is pluggable. You can replace the mock implementation with Tavily, SerpAPI, Exa, or a custom internal service."
    },
    {
      title: "Agent safety note",
      url: "https://search.local/safety",
      snippet: "Search and URL inspection responses are sanitized before entering the model loop."
    }
  ];
}

export async function openUrl(url: string) {
  const clean = sanitizeUrl(url);
  return {
    url: clean,
    title: "Safe URL Preview",
    preview:
      "This is a controlled URL preview adapter. In production, fetch metadata server-side with allowlists, HTML sanitization, and timeouts."
  };
}
