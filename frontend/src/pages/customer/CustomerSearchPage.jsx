import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Search, ArrowRight, Sparkles } from "lucide-react";
import api from "../../services/api";
import ProgressIndicator from "../../components/ProgressIndicator";

export default function CustomerSearchPage() {
  const [query, setQuery] = useState("");
  const [searched, setSearched] = useState("");
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [suggesting, setSuggesting] = useState(false);

  useEffect(() => {
    const term = query.trim();
    let active = true;
    setSuggestions([]);
    if (term.length < 2) return;
    const timer = setTimeout(() => {
      setSuggesting(true);
      api.get("/customer/live-products/search", { params: { q: term, gl: "in", hl: "en" } })
        .then((response) => {
          if (!active) return;
          const unique = new Map();
          for (const item of response.data.results || []) {
            const key = item.title.toLowerCase().replace(/\s+/g, " ").trim();
            if (!unique.has(key)) unique.set(key, item);
          }
          setSuggestions([...unique.values()].slice(0, 7));
        })
        .catch(() => { if (active) setSuggestions([]); })
        .finally(() => { if (active) setSuggesting(false); });
    }, 250);
    return () => { active = false; clearTimeout(timer); };
  }, [query]);

  const search = async (event) => {
    event.preventDefault();
    const term = query.trim();
    if (term.length < 2) {
      setError("Enter at least 2 characters to search.");
      return;
    }
    setLoading(true);
    setSearched(term);
    setProducts([]);
    setError("");
    try {
      const response = await api.get("/customer/live-products/search", { params: { q: term, gl: "in", hl: "en" } });
      setProducts(response.data.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Online search is temporarily unavailable.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-700 via-indigo-600 to-blue-600 p-6 text-white shadow-xl shadow-indigo-900/10 sm:p-9 lg:p-11">
        <div className="pointer-events-none absolute -right-20 -top-28 h-72 w-72 rounded-full border-[42px] border-white/[.06]" />
        <span className="relative inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-semibold"><Sparkles className="h-3.5 w-3.5" /> Mobile product explorer</span>
        <h1 className="relative mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">Find a phone that fits you.</h1>
        <p className="relative mt-2 max-w-2xl text-sm leading-6 text-indigo-100 sm:text-base">
          Search mobile models to explore prices, specifications, and available customer feedback.
        </p>
        <form onSubmit={search} className="relative mt-7 grid grid-cols-1 gap-3 rounded-2xl border border-white/20 bg-white/10 p-2 sm:grid-cols-[minmax(0,1fr)_auto]">
          <div className="relative">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input type="text" placeholder="Search a mobile phone or brand" value={query}
              onChange={(event) => setQuery(event.target.value)}
              className="w-full rounded-xl bg-white py-3 pl-10 pr-4 text-sm text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-indigo-300" />
            {(suggestions.length > 0 || suggesting) && (
              <div className="absolute inset-x-0 top-full z-20 mt-2 overflow-hidden rounded-xl border border-slate-200 bg-white text-slate-900 shadow-xl">
                {suggesting && <p className="px-4 py-3 text-xs text-slate-500">Finding matching phones…</p>}
                {suggestions.map((item, index) => (
                  <button type="button" key={item.page_token || item.product_id + index}
                    onClick={() => { setQuery(item.title); setSuggestions([]); }}
                    className="flex w-full items-center gap-3 border-b border-slate-100 px-4 py-3 text-left last:border-0 hover:bg-indigo-50">
                    {item.image_url && <img src={item.image_url} alt="" className="h-10 w-10 object-contain" />}
                    <span className="min-w-0 flex-1 truncate text-sm font-medium">{item.title}</span>
                    <span className="shrink-0 text-xs text-slate-500">{item.price || ""}</span>
                  </button>
                ))}
              </div>
            )}
          </div>
          <button type="submit" disabled={loading} className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-950 px-6 py-3 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-75">
            {loading ? "Searching" : <>Search mobiles <ArrowRight className="h-4 w-4" /></>}
          </button>
        </form>
      </div>
      {error && <p className="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">{error}</p>}
      {searched && !error && (
        <section className="mt-10">
          <h2 className="text-xl font-bold text-slate-900">Mobile matches</h2>
          <p className="mt-1 text-xs text-slate-500">Live results for {searched}.</p>
          {loading ? <ProgressIndicator label="Searching mobiles" detail="Finding matching listings and prices." /> :
            products.length === 0 ? <p className="mt-5 rounded-xl bg-white p-5 text-sm text-slate-500">No online matches for this search.</p> :
            <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {products.map((product, index) => (
                <article key={product.page_token || product.product_id + "-" + index} className="card-hover flex flex-col justify-between overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                  <div className="p-5">
                    {product.image_url && <div className="mb-4 flex h-40 items-center justify-center rounded-xl bg-slate-50 p-3"><img src={product.image_url} alt="" className="h-full w-full object-contain" /></div>}
                    <div className="min-w-0">
                      <h3 className="font-bold text-slate-900">{product.title}</h3>
                      {product.merchant && <p className="mt-1 text-xs text-slate-500">Listed by {product.merchant}</p>}
                      {product.price && <p className="mt-2 text-lg font-bold text-indigo-700">{product.price}</p>}
                      {(product.rating || product.review_count) && <p className="mt-1 text-xs text-amber-700">★ {product.rating || "—"} · {product.review_count || 0} ratings/reviews</p>}
                      {product.description && <p className="mt-3 line-clamp-3 text-sm text-slate-600">{product.description}</p>}
                    </div>
                  </div>
                  <div className="border-t border-slate-100 p-4">
                    <Link to={`/customer/live-products/${encodeURIComponent(product.product_id)}?gl=in${product.page_token ? `&page_token=${encodeURIComponent(product.page_token)}` : ""}${product.price ? `&listing_price=${encodeURIComponent(product.price)}` : ""}`}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3.5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700">
                      View details &amp; reviews <ArrowRight className="h-4 w-4" />
                    </Link>
                  </div>
                </article>
              ))}
            </div>}
        </section>
      )}
    </div>
  );
}
