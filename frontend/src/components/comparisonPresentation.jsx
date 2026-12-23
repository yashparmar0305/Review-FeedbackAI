import React from "react";
import { modelKey } from "./comparisonSearch";

const missing = "Not verified";
const keyFor = (name) => String(name || "").toLowerCase().replace(/[^a-z0-9]/g, "");

export function specificationRows(products) {
  const maps = products.map((product) => {
    const fields = new Map();
    for (const feature of product?.features || []) {
      const name = typeof feature === "string" ? feature : feature.title || feature.name || feature.key;
      if (!name) continue;
      const value = typeof feature === "string" ? "" : feature.value ?? feature.description ?? "";
      const key = keyFor(name);
      if (!fields.has(key) || !fields.get(key).value) fields.set(key, { name, value: String(value) });
    }
    return fields;
  });
  const keys = [...new Set(maps.flatMap((map) => [...map.keys()]))];
  const categories = [
    ["Display", /screen|display|resolution|refresh|brightness/],
    ["Camera", /camera|lens|sensor|megapixel/],
    ["Battery & charging", /battery|charg|power/],
    ["Performance", /processor|chip|cpu|ram|memory|storage|capacity/],
    ["Connectivity", /network|wifi|bluetooth|sim|5g|usb|connector|carrier/],
    ["Design & software", /weight|dimension|color|colour|water|operating|security|material/],
  ];
  const category = (key) => categories.findIndex(([, pattern]) => pattern.test(key));
  return keys.sort((a, b) => (category(a) < 0 ? 99 : category(a)) - (category(b) < 0 ? 99 : category(b)) || a.localeCompare(b))
    .map((key) => ({
      label: maps.find((map) => map.has(key)).get(key).name,
      values: maps.map((map) => map.get(key)?.value || missing),
      category: categories[category(key)]?.[0] || "Other specifications",
    }));
}

export function matchedReviews(product) {
  const expected = modelKey(product?.title || "");
  const seen = new Set();
  return (product?.reviews || []).filter((review) => {
    const mentioned = modelKey(review.title || "");
    if (expected && mentioned && (expected.base !== mentioned.base || expected.variant !== mentioned.variant)) return false;
    const key = String(review.text || "").trim().toLowerCase().replace(/\s+/g, " ");
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

export function ReviewCards({ reviews, tone }) {
  if (!reviews.length) return <span className="text-slate-500">No matching samples</span>;
  return <div className="space-y-2">
    <p className="text-xs text-slate-500">{reviews.length} samples</p>
    {reviews.slice(0, 3).map((review, index) => (
      <details key={index} className={`rounded-lg p-3 ${tone}`}>
        <summary className="cursor-pointer text-sm font-medium">
          {review.title || String(review.text).slice(0, 95) + (review.text.length > 95 ? "…" : "")}
        </summary>
        <p className="mt-2 whitespace-pre-line text-sm text-slate-700">{review.text}</p>
      </details>
    ))}
    {reviews.length > 3 && <details className="text-sm text-indigo-700">
      <summary className="cursor-pointer">View all {reviews.length} samples</summary>
      {reviews.slice(3).map((review, index) => <p key={index} className="mt-2 whitespace-pre-line rounded-lg bg-slate-50 p-3 text-slate-700">{review.text}</p>)}
    </details>}
  </div>;
}
