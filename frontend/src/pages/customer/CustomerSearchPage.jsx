import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import api from "../../services/api";
import ProgressIndicator from "../../components/ProgressIndicator";

export default function CustomerSearchPage() {
  const [query, setQuery] = useState("");
  const [searched, setSearched] = useState("");
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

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
      <div className="rounded-2xl bg-gradient-to-br from-indigo-700 via-indigo-600 to-blue-600 p-5 text-white shadow-lg sm:p-8 lg:p-10">
        <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl lg:text-4xl">Customer Review Intelligence</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-indigo-100 sm:text-base">
          Search live mobile listings to view prices, product details and customer reviews.
        </p>
        <form onSubmit={search} className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
          <div className="relative">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input type="text" placeholder="Search a mobile phone or brand" value={query}
              onChange={(event) => setQuery(event.target.value)}
              className="w-full rounded-xl bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 focus:outline-none" />
          </div>
          <button type="submit" disabled={loading} className="rounded-xl bg-slate-900 px-6 py-2.5 text-sm font-semibold text-white disabled:opacity-75">
            {loading ? "Searching" : "Search products"}
          </button>
        </form>
      </div>
      {error && <p className="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">{error}</p>}
      {searched && !error && (
        <section className="mt-10">
          <h2 className="text-xl font-bold text-slate-900">Live online product matches</h2>
          <p className="mt-1 text-xs text-slate-500">Live results for {searched}.</p>
          {loading ? <ProgressIndicator label="Searching mobiles" detail="Finding matching listings and prices." /> :
            products.length === 0 ? <p className="mt-5 rounded-xl bg-white p-5 text-sm text-slate-500">No online matches for this search.</p> :
            <div className="mt-5 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {products.map((product, index) => (
                <article key={product.page_token || product.product_id + "-" + index} className="card-hover flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex gap-4">
                    {product.image_url && <img src={product.image_url} alt="" className="h-20 w-20 rounded-lg object-contain" />}
                    <div className="min-w-0">
                      <h3 className="font-bold text-slate-900">{product.title}</h3>
                      {product.merchant && <p className="mt-1 text-xs text-slate-500">Listed by {product.merchant}</p>}
                      {product.price && <p className="mt-2 text-sm font-semibold text-slate-800">{product.price}</p>}
                      {(product.rating || product.review_count) && <p className="mt-1 text-xs text-amber-700">★ {product.rating || "—"} · {product.review_count || 0} ratings/reviews</p>}
                    </div>
                  </div>
                  {product.description && <p className="mt-3 line-clamp-3 text-sm text-slate-600">{product.description}</p>}
                  <Link to={`/customer/live-products/${encodeURIComponent(product.product_id)}?gl=in${product.page_token ? `&page_token=${encodeURIComponent(product.page_token)}` : ""}${product.price ? `&listing_price=${encodeURIComponent(product.price)}` : ""}`}
                    className="mt-5 inline-flex w-fit rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700">
                    View details &amp; reviews
                  </Link>
                </article>
              ))}
            </div>}
        </section>
      )}
    </div>
  );
}
