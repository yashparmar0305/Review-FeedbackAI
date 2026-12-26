import React, { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, Star } from "lucide-react";
import api from "../../services/api";
import LoadingState from "../../components/LoadingState";
import RetailerFeedback from "../../components/RetailerFeedback";

export default function CustomerLiveProductPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const country = (searchParams.get("gl") || "in").toLowerCase();
  const pageToken = searchParams.get("page_token");
  const listingPrice = searchParams.get("listing_price");
  const [product, setProduct] = useState(null);
  const [source, setSource] = useState("");
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);
  const [collection, setCollection] = useState(null);
  const [collectionError, setCollectionError] = useState("");
  const collectionLimit = 150;

  useEffect(() => {
    setLoading(true);
    setError("");
    api
      .get(`/customer/live-products/${encodeURIComponent(id)}`, { params: { gl: country, hl: "en", page_token: pageToken || undefined } })
      .then((res) => {
        setProduct(res.data.product);
        setSource(res.data.source);
        setMoreError("");
      })
      .catch((err) => setError(err.response?.data?.detail || "Could not load online product details."))
      .finally(() => setLoading(false));
  }, [id, country, pageToken, refreshKey]);

  useEffect(() => {
    setCollection(null);
    setCollectionError("");
    if (!product?.review_page_token || !product?.reviews_next_page_token) return;
    let active = true;
    let timer;
    const endpoint = `/customer/live-products/${encodeURIComponent(id)}/collection`;
    const params = { gl: country, hl: "en", title: product.title.slice(0, 300) };
    const poll = async () => {
      try {
        const response = await api.get(endpoint, { params });
        if (!active) return;
        setCollection(response.data);
        if (response.data.status === "collecting") timer = setTimeout(poll, 4000);
      } catch {
        if (active) setCollectionError("Review collection is temporarily unavailable.");
      }
    };
    api.post(endpoint, {
      title: params.title, page_token: product.review_page_token,
      cursor: product.reviews_next_page_token, reviews: product.reviews || [], limit: collectionLimit,
    }, { params }).then(() => { if (active) poll(); })
      .catch(() => { if (active) setCollectionError("Review collection could not start."); });
    return () => { active = false; clearTimeout(timer); };
  }, [product, id, country, collectionLimit]);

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
  const stores = (product.stores || [])
    .map((store, index) => {
      const price = store.numeric_price ?? store.extracted_price ?? store.price ?? store.extractedPrice;
      const numericPrice = typeof price === "number"
        ? price
        : Number(String(price || "").replace(/[^\d.]/g, ""));
      return { ...store, _index: index, _numericPrice: Number.isFinite(numericPrice) && numericPrice > 0 ? numericPrice : null };
    })
    .sort((a, b) => {
      if (a._numericPrice == null) return b._numericPrice == null ? a._index - b._index : 1;
      if (b._numericPrice == null) return -1;
      return a._numericPrice - b._numericPrice;
    });
  const bestPriceStore = stores.find((store) => store._numericPrice != null);
  const bestSupportStore = stores
    .filter((store) => Number(store.customer_service_rating ?? store.support_rating) > 0)
    .sort((a, b) => Number(b.customer_service_rating ?? b.support_rating) - Number(a.customer_service_rating ?? a.support_rating))[0];
  const reviews = (collection?.reviews || product.reviews || []).slice(0, 150);
  const reviewComponents = ["Operating system", "Display", "Camera", "Battery", "Charging", "Performance", "Design", "Audio", "Connectivity"];
  const componentSentiment = (component) => {
    const words = {
      "Operating system": /\b(?:software|ios|android|update|interface|os)\b/i,
      Display: /\b(?:display|screen|brightness|refresh rate)\b/i,
      Camera: /\b(?:camera|photo|video|lens|zoom)\b/i,
      Battery: /\b(?:battery|backup|drain|lasting)\b/i,
      Charging: /\b(?:charg|adapter)\w*\b/i,
      Performance: /\b(?:performance|processor|lag|fast|slow|gaming|speed)\b/i,
      Design: /\b(?:design|build|weight|feel|quality|look)\b/i,
      Audio: /\b(?:audio|speaker|sound|microphone)\b/i,
      Connectivity: /\b(?:network|signal|wifi|bluetooth|5g|connection)\b/i,
    }[component];
    const related = reviews.filter((review) => words.test(`${review.title || ""} ${review.text || ""}`));
    const counts = { positive: 0, negative: 0, neutral: 0 };
    related.forEach((review) => { counts[review.sentiment || "neutral"] += 1; });
    const total = related.length;
    const state = !total ? "Not mentioned" : counts.positive > counts.negative ? "Mostly positive" : counts.negative > counts.positive ? "Mostly negative" : "Mixed / neutral";
    return { total, state, counts };
  };
  const emojiFor = (sentiment) => sentiment === "positive" ? "😊" : sentiment === "negative" ? "😟" : "😐";

  const loadMoreReviews = async () => {
    if (!product.review_page_token || !product.reviews_next_page_token || loadingMore) return;
    setLoadingMore(true);
    setMoreError("");
    try {
      const response = await api.post(`/customer/live-products/${encodeURIComponent(id)}/reviews/next`, {
        title: product.title,
        page_token: product.review_page_token,
        cursor: product.reviews_next_page_token,
        reviews: product.reviews || [],
      }, { params: { gl: country, hl: "en" } });
      setProduct((current) => ({
        ...current,
        reviews: response.data.reviews,
        feedback_insights: response.data.feedback_insights,
        reviews_next_page_token: response.data.reviews_next_page_token,
      }));
    } catch (err) {
      setMoreError(err.response?.data?.detail || "Could not load more reviews. Refresh feedback to try again.");
    } finally {
      setLoadingMore(false);
    }
  };

  const insights = collection?.feedback_insights || product.feedback_insights || {};
  const topics = insights.topics || [];
  const summary = insights.summary;
  const groups = [
    { key: "positive", label: "😊 Positive", color: "bg-emerald-50 text-emerald-800" },
    { key: "negative", label: "😟 Negative", color: "bg-rose-50 text-rose-800" },
    { key: "neutral", label: "😐 Neutral / Mixed", color: "bg-slate-100 text-slate-700" },
  ];
  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link to="/customer" className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600"><ArrowLeft className="h-4 w-4" /> Back to search</Link>
      <section className="mt-5 flex flex-wrap items-center gap-5 rounded-2xl border bg-white p-6 shadow-sm">
        {images[0] && <img src={images[0]} alt={product.title} className="h-36 w-36 object-contain" />}
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{product.title}</h1>
          <p className="mt-2 text-xl font-semibold text-indigo-700">{bestPriceStore ? (bestPriceStore.price || `₹${bestPriceStore._numericPrice.toLocaleString("en-IN")}`) : product.price_range || listingPrice || "Price unavailable"}</p>
          <p className="mt-1 text-xs text-slate-500">{bestPriceStore ? "Lowest reported trusted offer" : listingPrice ? "Price from the search listing" : "Price reported by the catalog when available"}</p>
        </div>
      </section>
      <section className="mt-6 rounded-2xl border bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Trusted platforms and purchase links</h2>
        <p className="mt-1 text-sm text-slate-500">Listed prices are refreshed when you open this page. Confirm the final price and delivery at checkout.</p>
        {stores.length ? <div className="mt-4 divide-y divide-slate-100">{stores.map((store) => (
          <div key={store._index} className="flex flex-wrap items-center justify-between gap-3 py-4">
            <div><p className="font-semibold">{store.name || store.source || store.platform_domain}</p>
              <p className="text-xs text-slate-500">{store.delivery || "Delivery details unavailable"}</p>
              {store.rating != null && <p className="text-xs text-slate-500">Store rating {store.rating}/5</p>}
              <p className="text-xs text-slate-500">{store.customer_service_rating != null || store.support_rating != null ? `Support rating: ${store.customer_service_rating ?? store.support_rating}` : "Customer support rating unavailable"}</p>
              {store._index === bestSupportStore?._index && <p className="text-xs font-semibold text-emerald-700">Highest reported support rating</p>}
            </div>
            <div className="flex items-center gap-3">
              {store._index === bestPriceStore?._index && <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800">Lowest price</span>}
              <span className="font-bold">{store.price || (store._numericPrice ? `₹${store._numericPrice.toLocaleString("en-IN")}` : "Price unavailable")}</span>
              <a href={store.link} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white">Buy on platform <ExternalLink className="h-4 w-4" /></a>
            </div>
          </div>
        ))}</div> : <p className="mt-4 text-sm text-slate-500">No direct offers from supported trusted platforms were returned.</p>}
        {product.retailer_links?.length > 0 && (
          <div className="mt-5 border-t border-slate-100 pt-4">
            <h3 className="font-semibold text-slate-900">Additional retailer listings</h3>
            <p className="mt-1 text-xs text-slate-500">Search results for the same model. Variants and prices may differ. Check availability on the retailer website.</p>
            <div className="mt-2 divide-y divide-slate-100">{product.retailer_links.map((retailer) => (
              <div key={retailer.link} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div><p className="font-semibold">{retailer.platform_domain}</p><p className="text-xs text-slate-500">{retailer.name}</p><p className="text-xs text-slate-500">Price and support rating unavailable</p></div>
                <a href={retailer.link} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm font-semibold text-indigo-600">View listing <ExternalLink className="h-4 w-4" /></a>
              </div>
            ))}</div>
          </div>
        )}
      </section>
      <section className="mt-6 rounded-2xl border bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Mobile details</h2>
        {product.description && <p className="mt-3 whitespace-pre-line text-sm text-slate-700">{product.description}</p>}
        {product.rating != null && <p className="mt-3 font-semibold text-amber-700"><Star className="mr-1 inline h-4 w-4" /> {product.rating}/5</p>}
        <ul className="mt-3 space-y-2 text-sm text-slate-700">{highlights.map((item, index) => <li key={index}>• {typeof item === "string" ? item : item.title || item.name || JSON.stringify(item)}</li>)}</ul>
        <dl className="mt-3 divide-y divide-slate-100 text-sm">{features.map((item, index) => (
          <div key={index} className="flex justify-between gap-4 py-2"><dt className="text-slate-500">{typeof item === "string" ? item : item.title || item.name || `Feature ${index + 1}`}</dt><dd>{typeof item === "string" ? "" : item.value || item.description || "—"}</dd></div>
        ))}</dl>
        {!features.length && !highlights.length && <p className="mt-3 text-sm text-slate-500">Specifications were not returned.</p>}
      </section>
      <section className="mt-6">
        <div className="rounded-2xl border bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-slate-900">Feedback by mobile component</h2>
          <p className="mt-1 text-sm text-slate-500">Sentiment is based on reviews that mention each component.</p>
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead><tr className="border-b text-xs uppercase text-slate-500"><th className="px-3 py-3">Component</th><th className="px-3 py-3">Feedback sentiment</th><th className="px-3 py-3">Reviews mentioning it</th><th className="px-3 py-3">Positive / Negative / Neutral</th></tr></thead>
              <tbody>{reviewComponents.map((component) => {
                const result = componentSentiment(component);
                return <tr key={component} className="border-b last:border-0"><th className="px-3 py-3 font-semibold">{component}</th><td className="px-3 py-3">{result.state}</td><td className="px-3 py-3">{result.total}</td><td className="px-3 py-3">😊 {result.counts.positive} · 😟 {result.counts.negative} · 😐 {result.counts.neutral}</td></tr>;
              })}</tbody>
            </table>
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Customer feedback</h2>
            <p className="mt-1 text-xs text-slate-500">{reviews.length} reviews available. Sentiment and tone are estimates.</p>
          </div>
          <button type="button" onClick={() => setRefreshKey((value) => value + 1)} className="rounded-lg border border-indigo-200 bg-white px-3 py-2 text-sm font-semibold text-indigo-700">Refresh feedback</button>
        </div>
        {collection?.status === "collecting" && <p className="mt-3 text-sm text-indigo-700">Collecting reviews · {collection.count} of up to {collection.limit}</p>}
        {collection?.status === "paused" && <p className="mt-3 text-sm text-amber-800">Collection paused. Refresh to retry.</p>}
        {collectionError && <p className="mt-3 text-sm text-amber-800">{collectionError}</p>}
        {product.review_listing && <p className="mt-3 rounded-xl bg-indigo-50 p-3 text-sm text-indigo-900">Reviews are from another listing of the same model: {product.review_listing}. Storage or colour may differ.</p>}
        {!reviews.length && <p className="mt-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-900">No review text is currently available for this listing. Try refreshing or selecting another listing of the same model.</p>}
        <div className="mt-4 grid gap-4 lg:grid-cols-3">{groups.map((group) => {
          const items = reviews.filter((review) => review.sentiment === group.key);
          return <div key={group.key} className="rounded-2xl border bg-white p-4 shadow-sm">
            <h3 className={`rounded-lg px-3 py-2 font-bold ${group.color}`}>{group.label} ({items.length})</h3>
            {items.length ? <div className="mt-2 max-h-[34rem] space-y-3 overflow-y-auto overscroll-contain pr-2">{items.map((review, index) => <article key={index} className="rounded-xl bg-slate-50 p-3">
              <p className="text-xs font-semibold text-slate-600">{emojiFor(review.sentiment)} {review.tone}{review.rating != null ? ` · ★ ${review.rating}/5` : ""}</p>
              {review.title && <h4 className="mt-1 font-semibold">{review.title}</h4>}
              <div tabIndex={0} aria-label="Scrollable review text" className="mt-2 max-h-48 overflow-y-auto whitespace-pre-line rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">{review.text}</div>
              <p className="mt-2 text-xs text-slate-500">{review.author || "Anonymous"} {review.source ? `· ${review.source}` : ""} {review.date || ""}</p>
              {review.url && <a href={review.url} target="_blank" rel="noreferrer" className="text-xs text-indigo-600">Original review</a>}
            </article>)}</div> : <p className="mt-3 text-sm text-slate-500">No samples in this group.</p>}
          </div>;
        })}</div>
        {!collection && product.reviews_next_page_token && product.review_page_token && (
          <button type="button" disabled={loadingMore} onClick={loadMoreReviews}
            className="mt-4 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">
            {loadingMore ? "Loading reviews..." : "Load more reviews"}
          </button>
        )}
        {moreError && <p className="mt-3 text-sm text-amber-800">{moreError}</p>}
      </section>
      <section className="mt-6 grid gap-4 md:grid-cols-2">
        {[["What customers like", "positive"], ["Reported problems", "negative"]].map(([label, sentiment]) => (
          <div key={sentiment} className="rounded-2xl border bg-white p-5">
            <h2 className="font-bold text-slate-900">{label}</h2>
            {topics.some((topic) => topic.sentiment === sentiment) ? topics.filter((topic) => topic.sentiment === sentiment).map((topic) => <div key={topic.topic} className="mt-3 text-sm text-slate-700"><p className="font-semibold">{topic.topic} · {topic.mentions} mentions</p><p className="mt-1 text-slate-600">“{topic.example}”</p></div>) : <p className="mt-2 text-sm text-slate-500">No matching themes in the returned samples.</p>}
          </div>
        ))}
      </section>
      {/* <RetailerFeedback title={product.title} country={country} /> */}
      <section className="mt-6 rounded-2xl border border-indigo-200 bg-indigo-50 p-6">
        <h2 className="text-lg font-bold text-indigo-950">AI-Generated Summary</h2>
        <p className="mt-3 text-sm text-slate-700">{summary?.overall_summary || "A summary is unavailable because no review text was returned."}</p>
        {summary?.positive_highlights?.length > 0 && <div className="mt-4"><h3 className="font-semibold text-emerald-800">😊 Positive highlights</h3><ul className="mt-1 list-disc pl-5 text-sm text-slate-700">{summary.positive_highlights.map((text, index) => <li key={index}>{text}</li>)}</ul></div>}
        {summary?.negative_highlights?.length > 0 && <div className="mt-4"><h3 className="font-semibold text-rose-800">😟 Concerns</h3><ul className="mt-1 list-disc pl-5 text-sm text-slate-700">{summary.negative_highlights.map((text, index) => <li key={index}>{text}</li>)}</ul></div>}
        {summary && <p className="mt-2 text-xs text-slate-500">Based on available review samples.</p>}
      </section>
    </div>
  );
}
