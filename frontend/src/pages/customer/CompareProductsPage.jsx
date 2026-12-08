import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, GitCompare } from "lucide-react";
import api from "../../services/api";
import LoadingState from "../../components/LoadingState";

export default function CompareProductsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [allProducts, setAllProducts] = useState([]);
  const [selectedIds, setSelectedIds] = useState(() => {
    const raw = searchParams.get("ids") || "";
    return raw
      .split(",")
      .map((x) => Number(x.trim()))
      .filter((n) => !Number.isNaN(n) && n > 0);
  });
  const [compared, setCompared] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/products").then((res) => setAllProducts(res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (selectedIds.length < 2) {
      setCompared([]);
      return;
    }
    setLoading(true);
    setError("");
    api
      .get("/customer/products/compare", { params: { ids: selectedIds.join(",") } })
      .then((res) => setCompared(res.data.items || []))
      .catch((err) => setError(err.response?.data?.detail || "Comparison failed."))
      .finally(() => setLoading(false));
  }, [selectedIds]);

  const toggleProduct = (pid) => {
    setSelectedIds((prev) => {
      let next;
      if (prev.includes(pid)) next = prev.filter((id) => id !== pid);
      else if (prev.length >= 3) next = prev;
      else next = [...prev, pid];
      setSearchParams(next.length ? { ids: next.join(",") } : {});
      return next;
    });
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <Link to="/customer" className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline">
        <ArrowLeft className="h-4 w-4" />
        <span>Back to Search</span>
      </Link>

      <div className="mt-4 flex items-center gap-2">
        <GitCompare className="h-6 w-6 text-indigo-600" />
        <h1 className="text-2xl font-bold text-slate-900">Side-by-Side Product Comparison</h1>
      </div>
      <p className="mt-1 text-sm text-slate-600">Select 2 to 3 products below to compare sentiment, aspects, and AI summaries.</p>

      <div className="mt-5 flex flex-wrap gap-2">
        {allProducts.map((p) => {
          const active = selectedIds.includes(p.id);
          return (
            <button
              key={p.id}
              onClick={() => toggleProduct(p.id)}
              className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${
                active
                  ? "border-indigo-600 bg-indigo-600 text-white"
                  : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {p.name}
            </button>
          );
        })}
      </div>

      {error && (
        <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingState label="Comparing selected products" />
      ) : compared.length < 2 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          Pick at least 2 products above to view their side-by-side AI review intelligence.
        </div>
      ) : (
        <div className="mt-6 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {compared.map(({ product, analytics }) => (
            <div key={product.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <span className="rounded bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
                {product.category}
              </span>
              <h2 className="mt-2 text-lg font-bold text-slate-900">{product.name}</h2>
              <p className="text-xs text-slate-500">{product.brand}</p>

              <div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs">
                <div className="rounded-lg bg-emerald-50 p-2">
                  <p className="font-bold text-emerald-700">{analytics.positive_pct}%</p>
                  <p className="text-emerald-600">Positive</p>
                </div>
                <div className="rounded-lg bg-rose-50 p-2">
                  <p className="font-bold text-rose-700">{analytics.negative_pct}%</p>
                  <p className="text-rose-600">Negative</p>
                </div>
                <div className="rounded-lg bg-slate-100 p-2">
                  <p className="font-bold text-slate-700">{analytics.neutral_pct}%</p>
                  <p className="text-slate-500">Neutral</p>
                </div>
              </div>

              <div className="mt-4 border-t border-slate-100 pt-3 text-xs text-slate-600">
                <p>
                  <strong>Valid Reviews:</strong> {analytics.valid_reviews} ·{" "}
                  <strong>Buyers:</strong> {analytics.distinct_customers}
                </p>
                {analytics.ai_summary && (
                  <p className="mt-2 leading-relaxed text-slate-700">
                    {analytics.ai_summary.overall_summary}
                  </p>
                )}
              </div>

              <div className="mt-4">
                <Link
                  to={`/customer/products/${product.id}`}
                  className="text-xs font-semibold text-indigo-600 hover:underline"
                >
                  Open Full Report →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
