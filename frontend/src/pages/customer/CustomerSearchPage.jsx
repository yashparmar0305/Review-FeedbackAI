import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bookmark, BookmarkCheck, GitCompare, PlusCircle, Search } from "lucide-react";
import api, { API_BASE_URL } from "../../services/api";
import { useAuth } from "../../hooks/useAuth";
import LoadingState from "../../components/LoadingState";

export default function CustomerSearchPage() {
  const { user } = useAuth();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [products, setProducts] = useState([]);
  const [liveProducts, setLiveProducts] = useState([]);
  const [liveError, setLiveError] = useState("");
  const [market, setMarket] = useState("in");
  const [deviceType, setDeviceType] = useState("");
  const [liveLoading, setLiveLoading] = useState(false);
  const [favIds, setFavIds] = useState(new Set());
  const [compareIds, setCompareIds] = useState([]);
  const [showRequestForm, setShowRequestForm] = useState(false);
  const [reqForm, setReqForm] = useState({
    product_name: "",
    brand: "",
    category: "",
    product_link: "",
    notes: "",
  });
  const [reqSuccess, setReqSuccess] = useState("");
  const [loading, setLoading] = useState(true);

  const search = async () => {
    setLoading(true);
    const liveQuery = [query.trim(), category.trim(), deviceType].filter(Boolean).join(" ");
    setLiveProducts([]);
    setLiveError("");
    setLiveLoading(liveQuery.length >= 2);
    try {
      const [localResult, liveResult] = await Promise.all([
        api.get("/customer/products/search", { params: { q: query, category } }),
        liveQuery.length >= 2
          ? api
              .get("/customer/live-products/search", {
                params: { q: liveQuery, gl: market, hl: "en" },
              })
              .then((res) => ({ data: res.data }))
              .catch((err) => ({ error: err.response?.data?.detail || "Online search is temporarily unavailable." }))
          : Promise.resolve({ data: { results: [] } }),
      ]);
      setProducts(localResult.data);
      if (liveResult.error) {
        setLiveError(liveResult.error);
      } else {
        setLiveProducts(liveResult.data.results || []);
      }
    } finally {
      setLoading(false);
      setLiveLoading(false);
    }
  };

  useEffect(() => {
    search();
    if (user) {
      api
        .get("/customer/favourites")
        .then((res) => setFavIds(new Set(res.data.map((p) => p.id))))
        .catch(() => {});
    }
  }, [user]);

  const toggleFav = async (productId) => {
    if (!user) return;
    if (favIds.has(productId)) {
      await api.delete(`/customer/favourites/${productId}`);
      setFavIds((prev) => {
        const next = new Set(prev);
        next.delete(productId);
        return next;
      });
    } else {
      await api.post(`/customer/favourites/${productId}`);
      setFavIds((prev) => new Set(prev).add(productId));
    }
  };

  const toggleCompare = (productId) => {
    setCompareIds((prev) => {
      if (prev.includes(productId)) return prev.filter((id) => id !== productId);
      if (prev.length >= 3) return prev;
      return [...prev, productId];
    });
  };

  const handleRequestSubmit = async (e) => {
    e.preventDefault();
    setReqSuccess("");
    await api.post("/customer/product-requests", reqForm);
    setReqForm({ product_name: "", brand: "", category: "", product_link: "", notes: "" });
    setReqSuccess("Product request submitted for Admin review.");
    setShowRequestForm(false);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-indigo-700 via-indigo-600 to-blue-600 p-5 text-white shadow-lg shadow-indigo-900/10 sm:rounded-3xl sm:p-8 lg:p-10">
        <div className="pointer-events-none absolute -right-12 -top-24 h-64 w-64 rounded-full border-[32px] border-white/5" />
        <h1 className="relative text-2xl font-extrabold tracking-tight sm:text-3xl lg:text-4xl">Customer Review Intelligence</h1>
        <p className="relative mt-2 max-w-2xl text-sm leading-6 text-indigo-100 sm:text-base">
          Search your company's catalog and live online listings for phones and laptops. Open a result
          to view product details, ratings, and available customer reviews.
        </p>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            search();
          }}
          className="relative mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-[minmax(260px,1fr)_minmax(150px,190px)_minmax(160px,190px)_100px_auto]"
        >
          <div className="relative min-w-0 sm:col-span-2 xl:col-span-1">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search Samsung Galaxy S25, HP Pavilion, Smartphone, or URL..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full rounded-xl bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 focus:outline-none"
            />
          </div>
          <input
            type="text"
            placeholder="Category (optional)"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="w-full rounded-xl bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:outline-none"
          />
          <select
            aria-label="Device type"
            value={deviceType}
            onChange={(e) => setDeviceType(e.target.value)}
            className="w-full rounded-xl bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:outline-none"
          >
            <option value="">Phones and laptops</option>
            <option value="mobile phone">Mobile phones</option>
            <option value="laptop">Laptops</option>
          </select>
          <input
            type="text"
            aria-label="Shopping country code"
            placeholder="Country (IN)"
            title="Two-letter country code for online results"
            maxLength={2}
            value={market.toUpperCase()}
            onChange={(e) => setMarket(e.target.value.toLowerCase().replace(/[^a-z]/g, ""))}
            className="w-full rounded-xl bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-6 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-slate-800 disabled:cursor-wait disabled:opacity-75"
          >
            {loading ? <><span className="loading-ring h-4 w-4" /> Searching</> : "Search products"}
          </button>
        </form>
      </div>

      {/* Compare Bar & Missing Product Request */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          {compareIds.length >= 2 && (
            <Link
              to={`/customer/compare?ids=${compareIds.join(",")}`}
              className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              <GitCompare className="h-4 w-4" />
              <span>Compare Selected ({compareIds.length})</span>
            </Link>
          )}
          <span className="text-xs text-slate-500">
            Tip: Select 2–3 products to compare side-by-side.
          </span>
        </div>

        {user && (
          <button
            onClick={() => setShowRequestForm((s) => !s)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <PlusCircle className="h-4 w-4 text-indigo-600" />
            <span>Missing Product? Request It</span>
          </button>
        )}
      </div>

      {reqSuccess && (
        <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {reqSuccess}
        </div>
      )}

      {showRequestForm && (
        <form
          onSubmit={handleRequestSubmit}
          className="mt-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-base font-bold text-slate-900">Submit Missing Product Request</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <input
              type="text"
              required
              placeholder="Product Name *"
              value={reqForm.product_name}
              onChange={(e) => setReqForm({ ...reqForm, product_name: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Brand"
              value={reqForm.brand}
              onChange={(e) => setReqForm({ ...reqForm, brand: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Category"
              value={reqForm.category}
              onChange={(e) => setReqForm({ ...reqForm, category: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="mt-3 grid gap-4 sm:grid-cols-2">
            <input
              type="url"
              placeholder="Product URL (optional)"
              value={reqForm.product_link}
              onChange={(e) => setReqForm({ ...reqForm, product_link: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Notes"
              value={reqForm.notes}
              onChange={(e) => setReqForm({ ...reqForm, notes: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="mt-4 flex justify-end">
            <button
              type="submit"
              className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              Submit Request
            </button>
          </div>
        </form>
      )}

      {/* Local catalogue results */}
      {loading ? (
        <div className="mt-10 text-center text-sm text-slate-500">Searching products...</div>
      ) : products.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
          No matching products in your company's catalogue.
        </div>
      ) : (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((p) => {
            const isFav = favIds.has(p.id);
            const isComp = compareIds.includes(p.id);
            return (
              <div
                key={p.id}
                className="card-hover flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {p.category}
                      </span>
                      <h3 className="mt-2 text-lg font-bold text-slate-900">{p.name}</h3>
                      <p className="text-xs text-slate-500">{p.brand}</p>
                    </div>
                    {p.image_url && (
                      <img
                        src={
                          p.image_url.startsWith("http")
                            ? p.image_url
                            : `${API_BASE_URL}${p.image_url}`
                        }
                        alt={p.name}
                        className="h-14 w-14 rounded-lg border border-slate-200 object-cover"
                      />
                    )}
                  </div>
                  {p.description && (
                    <p className="mt-3 line-clamp-2 text-sm text-slate-600">{p.description}</p>
                  )}
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
                  <Link
                    to={`/customer/products/${p.id}`}
                    className="rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    View AI Report
                  </Link>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => toggleCompare(p.id)}
                      className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                        isComp
                          ? "border-emerald-600 bg-emerald-50 text-emerald-700"
                          : "border-slate-200 text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {isComp ? "Comparing" : "+ Compare"}
                    </button>
                    {user && (
                      <button
                        onClick={() => toggleFav(p.id)}
                        className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
                        title={isFav ? "Remove from favourites" : "Save to favourites"}
                      >
                        {isFav ? (
                          <BookmarkCheck className="h-4 w-4 text-indigo-600" />
                        ) : (
                          <Bookmark className="h-4 w-4" />
                        )}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {(query.trim() || category.trim() || deviceType) && (
        <section className="mt-10">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h2 className="text-xl font-bold text-slate-900">Live online product matches</h2>
              <p className="mt-1 text-xs text-slate-500">
                Google Shopping results for {market.toUpperCase()}; availability and review coverage vary by product and country.
              </p>
            </div>
            <span className="text-xs text-slate-500">Powered by SerpApi</span>
          </div>
          {liveLoading ? (
            <p className="mt-5 text-center text-sm text-slate-500">Searching live product listings...</p>
          ) : liveError ? (
            <p className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">{liveError}</p>
          ) : liveProducts.length === 0 ? (
            <p className="mt-5 rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-500">No online matches for this search.</p>
          ) : (
            <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {liveProducts.map((p) => (
                <article key={p.product_id} className="card-hover flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex gap-4">
                    {p.image_url && <img src={p.image_url} alt="" className="h-20 w-20 rounded-lg object-contain" />}
                    <div className="min-w-0">
                      <h3 className="font-bold text-slate-900">{p.title}</h3>
                      {p.merchant && <p className="mt-1 text-xs text-slate-500">Listed by {p.merchant}</p>}
                      {p.price && <p className="mt-2 text-sm font-semibold text-slate-800">{p.price}</p>}
                      {(p.rating || p.review_count) && (
                        <p className="mt-1 text-xs text-amber-700">★ {p.rating || "—"} · {p.review_count || 0} ratings/reviews</p>
                      )}
                    </div>
                  </div>
                  {p.description && <p className="mt-3 line-clamp-3 text-sm text-slate-600">{p.description}</p>}
                  <Link
                    to={`/customer/live-products/${encodeURIComponent(p.product_id)}?gl=${encodeURIComponent(market)}${p.page_token ? `&page_token=${encodeURIComponent(p.page_token)}` : ""}`}
                    className="mt-5 inline-flex w-fit rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    View details &amp; reviews
                  </Link>
                </article>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
