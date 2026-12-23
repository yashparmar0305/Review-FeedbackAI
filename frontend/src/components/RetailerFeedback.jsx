import React, { useEffect, useState } from "react";
import api from "../services/api";

export default function RetailerFeedback({ title, country }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!title) return;
    let active = true;
    setLoading(true);
    setError("");
    setItems([]);
    Promise.all([
      api.get("/customer/google-feedback", { params: { title, gl: country } }),
      api.get("/customer/retailer-feedback", { params: { title, gl: country } }).catch(() => ({ data: {} })),
    ])
      .then((responses) => { if (active) setItems(responses.flatMap((response) => response.data.excerpts || [])); })
      .catch(() => { if (active) setError("Retailer feedback could not be loaded."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [title, country]);

  return (
    <section className="mt-6 rounded-2xl border bg-white p-6">
      <h2 className="text-lg font-bold text-slate-900">Google search and retailer feedback</h2>
      <p className="mt-1 text-xs text-slate-500">Public search excerpts for this mobile. Open the source to verify the original content.</p>
      {loading && <p className="mt-3 text-sm text-slate-500">Loading retailer feedback...</p>}
      {error && <p className="mt-3 text-sm text-amber-800">{error}</p>}
      {!loading && !error && !items.length && <p className="mt-3 text-sm text-slate-500">No matching public excerpts were found.</p>}
      {["Google Search", "Amazon", "Flipkart", "Official website"].map((source) => {
        const matches = items.filter((item) => item.source === source);
        if (!matches.length) return null;
        return <div key={source} className="mt-4">
          <h3 className="font-semibold">{source}</h3>
          {matches.map((item) => <article key={item.url} className="mt-2 rounded-xl bg-slate-50 p-3">
            <p className="text-sm text-slate-700">{item.text}</p>
            <a href={item.url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-xs text-indigo-600">Read original page</a>
          </article>)}
        </div>;
      })}
    </section>
  );
}
