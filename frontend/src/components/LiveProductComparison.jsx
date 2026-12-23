import React, { useState } from "react";
import { GitCompare } from "lucide-react";
import api from "../services/api";
import { normalizePhoneQuery, groupComparisonResults } from "./comparisonSearch";
import { specificationRows, matchedReviews, ReviewCards } from "./comparisonPresentation";
import PhoneSearchInput from "./PhoneSearchInput";
import ProgressIndicator from "./ProgressIndicator";

export default function LiveProductComparison() {
  const market = "in";
  const [comparisonSlots, setComparisonSlots] = useState([
    { query: "", results: [], selected: null, detail: null, searching: false, loadingDetail: false, error: "" },
    { query: "", results: [], selected: null, detail: null, searching: false, loadingDetail: false, error: "" },
  ]);
  const [comparing, setComparing] = useState(false);
  const [differencesOnly, setDifferencesOnly] = useState(false);
  const [collapsed, setCollapsed] = useState({});
  const [pricePanels, setPricePanels] = useState([false, false]);

  const updateComparisonSlot = (index, changes) => {
    setComparisonSlots((current) => current.map((slot, slotIndex) => slotIndex === index ? { ...slot, ...changes } : slot));
  };

  const comparePhones = async (event) => {
    event.preventDefault();
    if (comparing) return;
    setComparing(true);
    setPricePanels([false, false]);
    await Promise.all(comparisonSlots.map(async (slot, index) => {
      const searchText = slot.query.trim();
      if (searchText.length < 2) {
        updateComparisonSlot(index, { error: "Enter a mobile model.", selected: null, detail: null });
        return;
      }
      updateComparisonSlot(index, { searching: true, error: "", selected: null, detail: null });
      try {
        const response = await api.get("/customer/live-products/search", { params: { q: normalizePhoneQuery(searchText), gl: market, hl: "en" } });
        const results = groupComparisonResults(searchText, response.data.results || []);
        updateComparisonSlot(index, { searching: false, error: results.length ? "" : "Exact model not found. Try the full model name." });
        if (results.length) await selectComparisonProduct(index, results[0].sellers[0]);
      } catch (err) {
        updateComparisonSlot(index, { searching: false, error: err.response?.data?.detail || "Could not search for this phone." });
      }
    }));
    setComparing(false);
  };

  const swapPhones = () => {
    setComparisonSlots((current) => [current[1], current[0]]);
    setPricePanels((current) => [current[1], current[0]]);
  };

  const selectComparisonProduct = async (index, product) => {
    updateComparisonSlot(index, { selected: product, detail: null, loadingDetail: true, error: "" });
    try {
      const response = await api.get(`/customer/live-products/${encodeURIComponent(product.product_id)}`, {
        params: { gl: market, hl: "en", page_token: product.page_token || undefined },
      });
      updateComparisonSlot(index, { detail: response.data.product, loadingDetail: false });
    } catch (err) {
      updateComparisonSlot(index, { loadingDetail: false, error: err.response?.data?.detail || "Could not load product details." });
    }
  };


  const comparedDetails = comparisonSlots.map((slot) => slot.detail);
  const comparedProductsReady = comparedDetails.every(Boolean);
  const reviewsFor = (product, sentiment) => matchedReviews(product).filter((review) => review.sentiment === sentiment);
  const comparisonRows = comparedProductsReady ? [
    { label: "Brand", values: comparedDetails.map((product) => product.brand || "Not provided") },
    { label: "Description", values: comparedDetails.map((product) => product.description || "Not provided") },
    { label: "Average rating", values: comparedDetails.map((product) => product.rating != null ? `★ ${product.rating} / 5` : "Not provided") },
    { label: "Ratings / reviews count", values: comparedDetails.map((product) => product.review_count != null ? Number(product.review_count).toLocaleString() : "Not provided") },
    { label: "Rating breakdown", values: comparedDetails.map((product) => product.ratings?.length ? product.ratings.map((rating, index) => <p key={index}>{typeof rating === "string" ? rating : `${rating.stars || rating.rating || "Rating"}: ${rating.count ?? rating.reviews ?? "—"}`}</p>) : "Not provided") },
    {
      label: "Product highlights",
      values: comparedDetails.map((product) => product.highlights?.length ? product.highlights.map((item, index) => <p key={index}>• {typeof item === "string" ? item : item.title || item.name || JSON.stringify(item)}</p>) : "Not provided"),
    },
    ...specificationRows(comparedDetails),
    ...[
      ["Positive feedback", "positive", "bg-emerald-50"],
      ["Negative feedback", "negative", "bg-rose-50"],
      ["Neutral / mixed feedback", "neutral", "bg-slate-100"],
    ].map(([label, sentiment, tone]) => ({
      label,
      values: comparedDetails.map((product) => <ReviewCards reviews={reviewsFor(product, sentiment)} tone={tone} />),
    })),
    {
      label: "AI comparison summary",
      values: comparedDetails.map((product) => product.feedback_insights?.summary?.overall_summary || "Summary unavailable"),
    },
  ] : [];
  const quickRows = comparedProductsReady ? specificationRows(comparedDetails)
    .filter((row) => ["Display", "Camera", "Battery & charging", "Performance"].includes(row.category))
    .filter((row, index, rows) => rows.findIndex((item) => item.category === row.category) === index)
    .slice(0, 4) : [];

  return (
    <>
      <section className="mt-6 rounded-2xl border border-indigo-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900"><GitCompare className="h-5 w-5 text-indigo-600" /> Compare two products</h2>
            <p className="mt-1 text-sm text-slate-600">Enter each exact mobile model to compare its specifications and feedback.</p>
          </div>
          {(comparisonSlots[0].selected || comparisonSlots[1].selected) && (
            <button type="button" onClick={() => setComparisonSlots([
              { query: "", results: [], selected: null, detail: null, searching: false, loadingDetail: false, error: "" },
              { query: "", results: [], selected: null, detail: null, searching: false, loadingDetail: false, error: "" },
            ])} className="text-xs font-semibold text-indigo-700 hover:underline">Clear comparison</button>
          )}
        </div>

        <form onSubmit={comparePhones} className="mt-6">
          <div className="grid items-center gap-3 md:grid-cols-[1fr_auto_1fr]">
            {comparisonSlots.map((slot, index) => (
              <React.Fragment key={index}>
                {index === 1 && <button type="button" onClick={swapPhones} disabled={comparing} aria-label="Swap phones" className="mx-auto rounded-full border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-bold text-indigo-700">⇄ VS</button>}
                <label className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <span className="mb-2 block text-sm font-bold text-slate-800">Phone {index + 1}</span>
                  <PhoneSearchInput index={index} value={slot.query} disabled={comparing}
                    onChange={(query) => updateComparisonSlot(index, { query, selected: null, detail: null, error: "" })} />
                  {slot.error && <span className="mt-2 block text-xs text-rose-700">{slot.error}</span>}
                </label>
              </React.Fragment>
            ))}
          </div>
          <div className="mt-5 flex justify-center">
            <button type="submit" disabled={comparing} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-8 py-3 text-sm font-bold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60">
              <GitCompare className="h-4 w-4" /> {comparing ? "Comparing phones…" : "Compare Phones"}
            </button>
          </div>
        </form>
        {comparing && <ProgressIndicator label="Comparing phones" detail="Loading matching models, specifications and feedback." />}

        {comparedProductsReady && (
          <>
            <div className="mt-8 grid gap-4 md:grid-cols-2">
              {comparedDetails.map((phone, index) => (
                <article key={index} className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-slate-50 p-5">
                  {phone.images?.[0] && <img src={phone.images[0]} alt="" className="h-24 w-20 object-contain" />}
                  <div><p className="text-xs font-semibold uppercase tracking-wide text-indigo-700">Phone {index + 1}</p>
                    <h3 className="mt-1 text-lg font-bold text-slate-900">{phone.title}</h3>
                    <p className="mt-1 text-sm text-slate-600">{phone.brand || "Brand unavailable"} {phone.rating != null ? ` · ★ ${phone.rating}/5` : ""}</p>
                  </div>
                </article>
              ))}
            </div>
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-lg font-bold text-slate-900">Specifications & feedback</h3>
              <label className="flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" checked={differencesOnly} onChange={(event) => setDifferencesOnly(event.target.checked)} /> Show differences only</label>
            </div>
            {quickRows.length > 0 && <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {quickRows.map((row) => <div key={row.category} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <h4 className="text-xs font-bold uppercase tracking-wide text-indigo-700">{row.category}</h4>
                <p className="mt-1 text-xs text-slate-500">{row.label}</p>
                {row.values.map((value, index) => <p key={index} className="mt-1 text-sm text-slate-700">Phone {index + 1} · {value}</p>)}
              </div>)}
            </div>}
          </>
        )}

        {comparedProductsReady ? (
          <div className="mt-6 overflow-x-auto rounded-xl border border-slate-200">
            <table className="min-w-full table-fixed divide-y divide-slate-200 text-sm">
              <thead className="bg-indigo-50 text-left">
                <tr>
                  <th className="w-44 px-4 py-4 text-xs font-bold uppercase tracking-wide text-slate-600">Product details</th>
                  {comparisonSlots.map((slot, index) => (
                    <th key={index} className="min-w-[260px] px-4 py-4 align-top">
                      <div className="flex items-center gap-3">
                        {comparedDetails[index].images?.[0] && <img src={comparedDetails[index].images[0]} alt="" className="h-14 w-14 object-contain" />}
                        <span className="text-sm font-bold text-slate-900">{comparedDetails[index].title || slot.selected.title}</span>
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {comparisonRows.filter((row) => !differencesOnly || !row.category || row.values[0] !== row.values[1]).map((row, rowIndex) => (
                  <React.Fragment key={`${row.label}-${rowIndex}`}>
                  {row.category && row.category !== comparisonRows[rowIndex - 1]?.category && (
                    <tr><th colSpan={3} className="bg-indigo-50 px-4 py-2 text-left">
                      <button type="button" aria-expanded={!collapsed[row.category]}
                        onClick={() => setCollapsed((current) => ({ ...current, [row.category]: !current[row.category] }))}
                        className="w-full text-left text-xs font-bold uppercase tracking-wide text-indigo-800">
                        {collapsed[row.category] ? "▸" : "▾"} {row.category}
                      </button>
                    </th></tr>
                  )}
                  {!collapsed[row.category] && <tr className="align-top">
                    <th className="bg-slate-50 px-4 py-4 text-left text-xs font-semibold text-slate-600">{row.label}</th>
                    {row.values.map((value, index) => <td key={index} className="px-4 py-4 leading-relaxed text-slate-700">{value}</td>)}
                  </tr>}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        ) : comparisonSlots.some((slot) => slot.selected) ? (
          <p className="mt-5 rounded-lg bg-indigo-50 p-4 text-sm text-indigo-800">Choose a product in both columns to see the full side-by-side comparison.</p>
        ) : null}
        {comparedProductsReady && (
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {comparedDetails.map((product, index) => (
              <div key={index} className="rounded-xl border border-slate-200 p-4">
                <button type="button" onClick={() => setPricePanels((current) => current.map((open, i) => i === index ? !open : open))}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
                  {pricePanels[index] ? "Hide Prices & Platforms" : "View Prices & Platforms"} · Product {index + 1}
                </button>
                {pricePanels[index] && (
                  <div className="mt-3 space-y-2">
                    {(product.stores || []).length ? product.stores.map((store, i) => (
                      <div key={i} className="rounded-lg bg-slate-50 p-3 text-sm">
                        <p className="font-semibold">{store.name || store.source || store.platform_domain}</p>
                        <p>{store.price || "Price unavailable"}</p>
                        {store.link && <a href={store.link} target="_blank" rel="noreferrer" className="text-indigo-700">Visit platform</a>}
                      </div>
                    )) : <p className="text-sm text-slate-500">No trusted offers available.</p>}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

    </>
  );
}
