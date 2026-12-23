export function normalizePhoneQuery(value) {
  return value.toLowerCase().replace(/\bi\s*phone\s*(\d+)/g, "iphone $1")
    .replace(/(\d)(promax|pro|max|plus|ultra|mini|edge|fe)\b/g, "$1 $2")
    .replace(/promax\b/g, "pro max").replace(/\s+/g, " ").trim();
}

export function modelKey(value) {
  const text = normalizePhoneQuery(value);
  const match = text.match(/\b(iphone\s*\d+|(?:galaxy\s*|samsung\s*)[samfz]\d+|pixel\s*\d+|oneplus\s*\d+)(?:\s*(pro max|pro xl|pro|plus|ultra|mini|edge|fe|fold|[arst])\b)?/);
  return match ? { base: match[1].replace(/\s/g, "").replace(/^galaxy|^samsung/, "samsung"), variant: match[2] || "" } : null;
}

export function groupComparisonResults(query, results) {
  const wanted = modelKey(query);
  const groups = new Map();
  for (const result of results) {
    const model = modelKey(result.title);
    const key = model ? `${model.base}:${model.variant}` : normalizePhoneQuery(result.title).split(/[|(]/)[0].trim();
    if (!groups.has(key)) groups.set(key, { key, model, sellers: [] });
    groups.get(key).sellers.push(result);
  }
  return [...groups.values()].filter((group) => !wanted || (group.model?.base === wanted.base && group.model?.variant === wanted.variant))
    .sort((a, b) => Number(b.model?.variant === wanted?.variant) - Number(a.model?.variant === wanted?.variant));
}
