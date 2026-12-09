export function isSyntheticTextbookUrl(url) {
  return String(url || "").startsWith("https://ir-textbook.example.edu/");
}

export function getPageReaderPath(url) {
  return `/page?url=${encodeURIComponent(url)}`;
}

export function formatScore(num, digits = 4) {
  return Number(num ?? 0).toFixed(digits);
}
