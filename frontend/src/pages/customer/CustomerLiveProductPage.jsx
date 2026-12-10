import React, { useEffect, useState } from "react";
import { Link, useLocation, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, LockKeyhole, Star } from "lucide-react";
import api from "../../services/api";
import LoadingState from "../../components/LoadingState";

export default function CustomerLiveProductPage() {
  const { id } = useParams();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const country = (searchParams.get("gl") || "in").toLowerCase();
  const pageToken = searchParams.get("page_token");
  const [product, setProduct] = useState(null);
  const [source, setSource] = useState("");
  const [isPreview, setIsPreview] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    api
      .get(`/customer/live-products/${encodeURIComponent(id)}`, { params: { gl: country, hl: "en", page_token: pageToken || undefined } })
      .then((res) => {
        setProduct(res.data.product);
        setSource(res.data.source);
        setIsPreview(Boolean(res.data.is_preview));
      })
      .catch((err) => setError(err.response?.data?.detail || "Could not load online product details."))
      .finally(() => setLoading(false));
  }, [id, country, pageToken]);

  if (loading) return <LoadingState label="Loading live product details and reviews" />;
  if (error) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10">
        <Link to="/customer" className="inline-flex items-center gap-1 text-sm text-indigo-600"><ArrowLeft className="h-4 w-4" /> Back to search</Link>
        <p className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">{error}</p>
      </div>
    );
  }

  const images = product.images || [];
  const features = product.features || [];
  const highlights = product.highlights || [];
  const stores = product.stores || [];
  const reviews = product.reviews || [];

  if (isPreview) {
    const next = `${location.pathname}${location.search}`;
    return (
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        <Link to="/customer" className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600 hover:underline"><ArrowLeft className="h-4 w-4" /> Back to Product Search</Link>
        <section className="mt-5 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="grid gap-5 p-6 sm:grid-cols-[180px_1fr]">
            {images[0] && <img src={images[0]} alt={product.title} className="mx-auto max-h-44 max-w-full object-contain" />}
            <div>
              <span className="rounded bg-indigo-50 px-2 py-1 text-xs font-semibold text-indigo-700">Live online product</span>
              <h1 className="mt-3 text-2xl font-bold text-slate-900">{product.title}</h1>
              {product.brand && <p className="mt-1 text-sm text-slate-500">{product.brand}</p>}
              {product.description && <p className="mt-3 whitespace-pre-line text-sm text-slate-700">{product.description}</p>}
              {(product.rating != null || product.price_range) && <p className="mt-3 text-sm text-slate-700">{product.rating != null ? `★ ${product.rating}/5` : ""}{product.price_range ? ` · ${product.price_range}` : ""}</p>}
            </div>
          </div>
          <div className="border-t border-indigo-100 bg-indigo-50/70 p-6">
            <div className="flex items-start gap-3"><LockKeyhole className="mt-0.5 h-5 w-5 shrink-0 text-indigo-700" /><div><h2 className="font-bold text-slate-900">You’re viewing a 10% preview</h2><p className="mt-1 text-sm text-slate-600">Sign in or create a free account to unlock full specifications and available reviews.</p></div></div>
            {reviews[0] && <p className="mt-4 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700">Review preview: {reviews[0].text}</p>}
            <div className="mt-5 flex flex-wrap gap-3"><Link to={`/login?next=${encodeURIComponent(next)}`} className="rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white">Sign in to see full details</Link><Link to={`/register?next=${encodeURIComponent(next)}`} className="rounded-lg border border-indigo-200 bg-white px-4 py-2.5 text-sm font-semibold text-indigo-700">Create free account</Link></div>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link to="/customer" className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600 hover:underline">
        <ArrowLeft className="h-4 w-4" /> Back to Product Search
      </Link>

      <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="grid gap-6 md:grid-cols-[220px_1fr]">
          {images[0] && <img src={images[0]} alt={product.title} className="mx-auto max-h-56 max-w-full object-contain" />}
          <div>
            <span className="rounded bg-indigo-50 px-2 py-1 text-xs font-semibold text-indigo-700">Live online product</span>
            <h1 className="mt-3 text-2xl font-bold text-slate-900">{product.title}</h1>
            {product.brand && <p className="mt-1 text-sm text-slate-500">{product.brand}</p>}
            {product.description && <p className="mt-4 whitespace-pre-line text-sm leading-relaxed text-slate-700">{product.description}</p>}
            <div className="mt-5 flex flex-wrap gap-3">
              {product.rating != null && (
                <div className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-900">
                  <span className="inline-flex items-center gap-1 font-bold"><Star className="h-4 w-4 fill-amber-400 text-amber-500" /> {product.rating}/5</span>
                  <span className="ml-2 text-xs">average rating</span>
                </div>
              )}
              {product.review_count != null && (
                <div className="rounded-xl bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-800">
                  {Number(product.review_count).toLocaleString()} reviews/ratings
                </div>
              )}
              {product.price_range && <div className="rounded-xl bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-800">{product.price_range}</div>}
            </div>
            <p className="mt-4 text-xs text-slate-400">Market: {country.toUpperCase()} · Data source: {source}</p>
          </div>
        </div>
      </section>

      {(highlights.length > 0 || features.length > 0) && (
        <section className="mt-6 grid gap-6 md:grid-cols-2">
          {highlights.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">Product highlights</h2>
              <ul className="mt-3 space-y-2 text-sm text-slate-700">
                {highlights.slice(0, 12).map((item, index) => <li key={index}>• {typeof item === "string" ? item : item.title || item.name || JSON.stringify(item)}</li>)}
              </ul>
            </div>
          )}
          {features.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">Specifications</h2>
              <dl className="mt-3 space-y-2 text-sm">
                {features.slice(0, 20).map((item, index) => (
                  <div key={index} className="flex justify-between gap-4 border-b border-slate-100 pb-2">
                    <dt className="text-slate-500">{item.title || item.name || `Feature ${index + 1}`}</dt>
                    <dd className="text-right text-slate-800">{item.value || item.description || "—"}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}
        </section>
      )}

      {stores.length > 0 && (
        <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Available stores and offers</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {stores.slice(0, 8).map((store, index) => (
              <div key={index} className="flex items-center justify-between gap-3 rounded-xl bg-slate-50 p-3 text-sm">
                <span className="font-medium text-slate-800">{store.name || store.source || "Store"}</span>
                <span className="flex items-center gap-3 text-slate-600">{store.price || store.delivery || ""}{store.link && <a href={store.link} target="_blank" rel="noreferrer" aria-label="Open store offer"><ExternalLink className="h-4 w-4" /></a>}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Customer reviews</h2>
            <p className="mt-1 text-xs text-slate-500">Review excerpts are shown with their original source when provided by the catalog.</p>
          </div>
          {product.review_count != null && <span className="text-xs text-slate-500">{Number(product.review_count).toLocaleString()} total ratings/reviews</span>}
        </div>
        {reviews.length === 0 ? (
          <p className="mt-5 text-sm text-slate-500">The online catalog did not return review text for this product. Its rating count may still be available.</p>
        ) : (
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {reviews.map((review, index) => (
              <article key={index} className="rounded-xl border border-slate-100 bg-slate-50 p-4">
                <div className="flex items-start justify-between gap-3">
                  <h3 className="font-semibold text-slate-900">{review.title || "Customer review"}</h3>
                  {review.rating != null && <span className="shrink-0 text-sm font-semibold text-amber-700">★ {review.rating}/5</span>}
                </div>
                <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-700">{review.text}</p>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                  <span>{review.author || "Anonymous"}{review.date ? ` · ${review.date}` : ""}{review.source ? ` · ${review.source}` : ""}</span>
                  {review.url && <a href={review.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-indigo-600 hover:underline">Original review <ExternalLink className="h-3 w-3" /></a>}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
