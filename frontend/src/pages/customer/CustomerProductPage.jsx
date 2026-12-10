import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, LockKeyhole, Sparkles, ThumbsDown, ThumbsUp, MinusCircle } from "lucide-react";
import api, { API_BASE_URL } from "../../services/api";
import LoadingState from "../../components/LoadingState";
import { useAuth } from "../../hooks/useAuth";

export default function CustomerProductPage() {
  const { id } = useParams();
  const { user, loading: authLoading } = useAuth();
  const [data, setData] = useState(null);
  const [moreReviews, setMoreReviews] = useState({ positive: [], negative: [], neutral: [] });
  const [loading, setLoading] = useState(true);
  const [loadingMoreCategory, setLoadingMoreCategory] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (authLoading) return;
    setLoading(true);
    setMoreReviews({ positive: [], negative: [], neutral: [] });
    api
      .get(`/customer/products/${id}/insights`, {
        params: { limit: 150, offset: 0 },
      })
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load product report."))
      .finally(() => setLoading(false));
  }, [id, authLoading, user]);

  const loadMoreReviews = async (sentiment) => {
    if (!data || loadingMoreCategory) return;
    setLoadingMoreCategory(sentiment);
    try {
      const loadedForSentiment = (data.original_reviews?.items || []).filter((review) => review.sentiment === sentiment).length;
      const offset = loadedForSentiment + (moreReviews[sentiment]?.length || 0);
      const res = await api.get(`/customer/products/${id}/insights`, {
        params: { sentiment, limit: 50, offset },
      });
      setMoreReviews((current) => ({ ...current, [sentiment]: [...current[sentiment], ...(res.data.original_reviews?.items || [])] }));
    } catch (err) {
      setError(err.response?.data?.detail || "Could not load more reviews.");
    } finally {
      setLoadingMoreCategory("");
    }
  };

  if (authLoading || (loading && !data)) return <LoadingState label="Loading product intelligence" />;
  if (error) {
    return <div className="p-10 text-center text-sm text-rose-600">{error}</div>;
  }

  if (data.is_preview) {
    const next = `/customer/products/${id}`;
    const previewProduct = data.product;
    return (
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        <Link to="/customer" className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Product Search
        </Link>
        <section className="mt-5 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="grid gap-5 p-6 sm:grid-cols-[160px_1fr]">
            {previewProduct.image_url && <img src={previewProduct.image_url.startsWith("http") ? previewProduct.image_url : `${API_BASE_URL}${previewProduct.image_url}`} alt={previewProduct.name} className="h-36 w-36 rounded-xl object-cover" />}
            <div>
              <span className="rounded bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">{previewProduct.category}</span>
              <h1 className="mt-2 text-2xl font-bold text-slate-900">{previewProduct.name}</h1>
              <p className="mt-1 text-sm text-slate-500">Brand: {previewProduct.brand}</p>
              {previewProduct.description && <p className="mt-3 text-sm text-slate-700">{previewProduct.description}</p>}
            </div>
          </div>
          <div className="border-t border-indigo-100 bg-indigo-50/70 p-6">
            <div className="flex items-start gap-3">
              <LockKeyhole className="mt-0.5 h-5 w-5 shrink-0 text-indigo-700" />
              <div>
                <h2 className="font-bold text-slate-900">You’re viewing a 10% preview</h2>
                <p className="mt-1 text-sm text-slate-600">Sign in or create a free customer account to see full product details and reviews grouped by sentiment.</p>
              </div>
            </div>
            {data.preview_review && (
              <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-semibold text-slate-500">Small review preview · {data.preview_review.source}</p>
                <p className="mt-2 text-sm text-slate-800">{data.preview_review.text}</p>
              </div>
            )}
            <div className="mt-5 flex flex-wrap gap-3">
              <Link to={`/login?next=${encodeURIComponent(next)}`} className="rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700">Sign in to see full details</Link>
              <Link to={`/register?next=${encodeURIComponent(next)}`} className="rounded-lg border border-indigo-200 bg-white px-4 py-2.5 text-sm font-semibold text-indigo-700 hover:bg-indigo-50">Create free account</Link>
            </div>
          </div>
        </section>
      </div>
    );
  }

  const { product, metrics, ai_summary, common_themes, original_reviews } = data;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link to="/customer" className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline">
        <ArrowLeft className="h-4 w-4" />
        <span>Back to Product Search</span>
      </Link>

      {/* Product Header */}
      <div className="mt-4 flex flex-wrap items-start justify-between gap-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex gap-5">
          {product.image_url && (
            <img
              src={
                product.image_url.startsWith("http")
                  ? product.image_url
                  : `${API_BASE_URL}${product.image_url}`
              }
              alt={product.name}
              className="h-24 w-24 rounded-xl border border-slate-200 object-cover"
            />
          )}
          <div>
            <span className="rounded bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
              {product.category}
            </span>
            <h1 className="mt-2 text-2xl font-bold text-slate-900">{product.name}</h1>
            <p className="text-sm font-medium text-slate-500">Brand: {product.brand}</p>
            {product.description && <p className="mt-2 max-w-2xl text-sm text-slate-600">{product.description}</p>}
            {product.product_link && (
              <a
                href={product.product_link}
                target="_blank"
                rel="noreferrer"
                className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline"
              >
                <span>Product Reference Link</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
          </div>
        </div>

        <div className="text-right">
          <p className="text-xs font-medium text-slate-500">Verified Valid Reviews</p>
          <p className="text-3xl font-bold text-slate-900">{metrics.valid_reviews}</p>
          <p className="text-xs text-slate-500">{metrics.distinct_customers} distinct customers</p>
        </div>
      </div>

      {/* Sentiment Distribution Bar */}
      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4">
          <div className="flex items-center gap-2 text-emerald-800">
            <ThumbsUp className="h-4 w-4" />
            <span className="text-sm font-semibold">Positive</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-emerald-700">{metrics.positive_pct}%</p>
        </div>
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4">
          <div className="flex items-center gap-2 text-rose-800">
            <ThumbsDown className="h-4 w-4" />
            <span className="text-sm font-semibold">Negative</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-rose-700">{metrics.negative_pct}%</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-100 p-4">
          <div className="flex items-center gap-2 text-slate-700">
            <MinusCircle className="h-4 w-4" />
            <span className="text-sm font-semibold">Neutral / Mixed</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-slate-800">{metrics.neutral_pct}%</p>
        </div>
      </div>

      {/* Grounded AI Summary (Visually Separate from Original Reviews) */}
      <div className="mt-6 rounded-2xl border border-indigo-200 bg-indigo-50/70 p-6">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-base font-bold text-indigo-950">
            <Sparkles className="h-5 w-5 text-indigo-600" />
            <span>AI-Generated Summary (Separated from Original Reviews)</span>
          </h2>
          {ai_summary?.provider_used && (
            <span className="rounded bg-white px-2.5 py-0.5 text-xs font-medium text-indigo-700">
              {ai_summary.provider_used}
            </span>
          )}
        </div>
        {ai_summary ? (
          <>
            <p className="mt-3 text-sm leading-relaxed text-slate-800">{ai_summary.overall_summary}</p>
            <div className="mt-4 grid gap-4 sm:grid-cols-3">
              <div className="rounded-xl bg-white p-4">
                <p className="text-xs font-bold uppercase text-emerald-700">What Customers Like</p>
                <ul className="mt-2 space-y-1 text-xs text-slate-700">
                  {(ai_summary.positive_highlights || []).map((item, idx) => (
                    <li key={idx}>• {item}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl bg-white p-4">
                <p className="text-xs font-bold uppercase text-rose-700">Common Complaints</p>
                <ul className="mt-2 space-y-1 text-xs text-slate-700">
                  {(ai_summary.negative_highlights || []).map((item, idx) => (
                    <li key={idx}>• {item}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl bg-white p-4">
                <p className="text-xs font-bold uppercase text-slate-600">Neutral Features</p>
                <ul className="mt-2 space-y-1 text-xs text-slate-700">
                  {(ai_summary.neutral_highlights || []).map((item, idx) => (
                    <li key={idx}>• {item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </>
        ) : (
          <p className="mt-2 text-sm text-slate-600">AI analysis has not been run for this product yet.</p>
        )}
      </div>

      {/* Common AI Themes */}
      {common_themes?.length > 0 && (
        <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Recurring Feedback Clusters</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {common_themes.slice(0, 6).map((t) => (
              <div key={t.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-indigo-700">{t.topic}</span>
                  <span className="text-xs text-slate-500">
                    {t.mention_count} mentions ({t.distinct_customer_count} buyers)
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-700">{t.common_summary}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Original Reviews Section */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">Original Customer Reviews</h2>
            <p className="text-xs text-slate-500">Unedited customer feedback with source and date traceability.</p>
          </div>
        </div>

        <div className="mt-5 grid items-start gap-4 lg:grid-cols-3">
          {[
            { key: "positive", title: "Positive", count: metrics.positive_count || 0, panel: "border-emerald-200", header: "border-emerald-100 bg-emerald-50", titleColor: "text-emerald-800", countColor: "text-emerald-700" },
            { key: "negative", title: "Negative", count: metrics.negative_count || 0, panel: "border-rose-200", header: "border-rose-100 bg-rose-50", titleColor: "text-rose-800", countColor: "text-rose-700" },
            { key: "neutral", title: "Neutral / Mixed", count: metrics.neutral_count || 0, panel: "border-slate-200", header: "border-slate-100 bg-slate-50", titleColor: "text-slate-800", countColor: "text-slate-700" },
          ].map((section) => {
            const reviewsInSection = [
              ...(original_reviews?.items || []).filter((review) => review.sentiment === section.key),
              ...(moreReviews[section.key] || []),
            ];
            return (
              <section key={section.key} className={`overflow-hidden rounded-xl border bg-white ${section.panel}`}>
                <div className={`flex items-center justify-between border-b px-4 py-3 ${section.header}`}>
                  <h3 className={`font-bold ${section.titleColor}`}>{section.title}</h3>
                  <span className={`rounded-full bg-white px-2.5 py-0.5 text-xs font-semibold ${section.countColor}`}>{section.count}</span>
                </div>
                <div className="max-h-[620px] space-y-3 overflow-y-auto p-3">
                  {reviewsInSection.length === 0 ? (
                    <p className="rounded-lg bg-slate-50 p-4 text-center text-sm text-slate-500">No reviews in this category yet.</p>
                  ) : reviewsInSection.map((rev) => (
                    <article key={rev.id} className="rounded-lg border border-slate-100 p-3">
                      <div className="text-[11px] text-slate-500">{rev.source}{rev.review_date ? ` · ${rev.review_date}` : ""}{rev.is_mixed ? " · Mixed review" : ""}</div>
                      <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-800">{rev.original_text}</p>
                    </article>
                  ))}
                </div>
                {reviewsInSection.length < section.count && (
                  <div className="border-t border-slate-100 p-3">
                    <button type="button" onClick={() => loadMoreReviews(section.key)} disabled={Boolean(loadingMoreCategory)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60">
                      {loadingMoreCategory === section.key ? "Loading…" : "Load more reviews"}
                    </button>
                  </div>
                )}
              </section>
            );
          })}
        </div>
      </div>
    </div>
  );
}
