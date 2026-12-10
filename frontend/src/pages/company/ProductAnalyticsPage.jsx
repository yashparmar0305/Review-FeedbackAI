import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Download,
  FileSpreadsheet,
  Play,
  RefreshCw,
  Search,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api from "../../services/api";
import LoadingState from "../../components/LoadingState";

const TABS = [
  "All",
  "Positive",
  "Negative",
  "Neutral",
  "Duplicate",
  "AI Grouped",
  "Product Insights",
  "Download Report",
];

const SENTIMENT_COLORS = {
  positive: "#16a34a",
  negative: "#dc2626",
  neutral: "#64748b",
};

export default function ProductAnalyticsPage() {
  const { id } = useParams();
  const [product, setProduct] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [groups, setGroups] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [activeTab, setActiveTab] = useState("All");
  const [keyword, setKeyword] = useState("");
  const [topicFilter, setTopicFilter] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadSummary, setUploadSummary] = useState(null);
  const [jobStatus, setJobStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [pollingError, setPollingError] = useState("");
  const actionLock = useRef(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [prodRes, anaRes, grpRes, recRes] = await Promise.all([
        api.get(`/products/${id}`),
        api.get(`/products/${id}/analytics`),
        api.get(`/products/${id}/groups`),
        api.get(`/products/${id}/recommendations`),
      ]);
      setProduct(prodRes.data);
      setAnalytics(anaRes.data);
      setGroups(grpRes.data);
      setRecommendations(recRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load product analytics.");
    } finally {
      setLoading(false);
    }
  }, [id]);

  const loadReviews = useCallback(async () => {
    try {
      const params = { limit: 150 };
      if (activeTab === "Positive") params.sentiment = "positive";
      if (activeTab === "Negative") params.sentiment = "negative";
      if (activeTab === "Neutral") params.sentiment = "neutral";
      if (activeTab === "Duplicate") params.duplicate_only = true;
      if (keyword.trim()) params.keyword = keyword.trim();
      if (topicFilter.trim()) params.topic = topicFilter.trim();

      const res = await api.get(`/products/${id}/reviews`, { params });
      setReviews(res.data.items || []);
    } catch {
      // ignore transient filter error
    }
  }, [id, activeTab, keyword, topicFilter]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    loadReviews();
  }, [loadReviews]);

  // Keep checking the job through brief network failures; a single failed poll
  // should not make a running job look permanently frozen.
  useEffect(() => {
    if (!jobStatus || jobStatus.status === "completed" || jobStatus.status === "failed") {
      return;
    }
    let cancelled = false;
    let timer;
    const poll = async () => {
      try {
        const res = await api.get(`/jobs/${jobStatus.job_id}`);
        if (cancelled) return;
        setPollingError("");
        setJobStatus(res.data);
        if (res.data.status === "completed") {
          await loadAll();
          await loadReviews();
        } else if (res.data.status === "failed") {
          setError(res.data.error_message || "AI analysis failed.");
        } else {
          timer = setTimeout(poll, 2000);
        }
      } catch {
        if (!cancelled) {
          setPollingError("Connection paused; retrying job status automatically…");
          timer = setTimeout(poll, 5000);
        }
      }
    };
    timer = setTimeout(poll, 1500);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobStatus?.job_id, jobStatus?.status, loadAll, loadReviews]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile || actionLock.current) return;
    actionLock.current = true;
    setBusy(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      const res = await api.post(`/products/${id}/upload`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadSummary(res.data);
      setSelectedFile(null);
      await loadAll();
      await loadReviews();
    } catch (err) {
      setError(err.response?.data?.detail || "File upload failed.");
    } finally {
      actionLock.current = false;
      setBusy(false);
    }
  };

  const handleAnalyze = async () => {
    if (actionLock.current || ["pending", "running"].includes(jobStatus?.status)) return;
    actionLock.current = true;
    setBusy(true);
    setError("");
    try {
      const res = await api.post(`/products/${id}/analyze`);
      setJobStatus({ ...res.data, progress: res.data.progress ?? 5 });
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to start AI analysis.");
    } finally {
      actionLock.current = false;
      setBusy(false);
    }
  };

  const handleDownload = async (format) => {
    try {
      const res = await api.get(`/products/${id}/export/${format}`, { responseType: "blob" });
      const blob = new Blob([res.data], {
        type: format === "pdf" ? "application/pdf" : "text/csv",
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `product_${id}_report.${format}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.response?.data?.detail || `Failed to download ${format.toUpperCase()} report.`);
    }
  };

  if (loading && !analytics) return <LoadingState label="Loading product analytics" />;

  const pieData = analytics
    ? [
        { name: "Positive", value: analytics.positive_count, color: SENTIMENT_COLORS.positive },
        { name: "Negative", value: analytics.negative_count, color: SENTIMENT_COLORS.negative },
        { name: "Neutral / Mixed", value: analytics.neutral_count, color: SENTIMENT_COLORS.neutral },
      ].filter((d) => d.value > 0)
    : [];

  const aspectData = analytics?.aspect_breakdown
    ? Object.entries(analytics.aspect_breakdown).map(([aspect, counts]) => ({
        aspect,
        positive: counts.positive || 0,
        negative: counts.negative || 0,
        neutral: counts.neutral || 0,
      }))
    : [];

  const availableTopics = aspectData.map((a) => a.aspect);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <Link to="/company" className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline">
        <ArrowLeft className="h-4 w-4" />
        <span>Back to Company Products</span>
      </Link>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{product?.name || "Product Analytics"}</h1>
          <p className="text-sm text-slate-500">
            {product?.brand} · {product?.category}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={handleAnalyze}
            disabled={busy || ["pending", "running"].includes(jobStatus?.status)}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {busy || ["pending", "running"].includes(jobStatus?.status) ? <span className="loading-ring h-4 w-4" /> : <Play className="h-4 w-4" />}
            <span>{busy ? "Starting analysis…" : jobStatus?.status === "pending" ? "Analysis queued" : jobStatus?.status === "running" ? "Analysis running" : "Run AI Analysis"}</span>
          </button>
          <button
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Async Job Status Bar */}
      {jobStatus && (
        <div className="mt-4 rounded-xl border border-indigo-200 bg-indigo-50 p-4">
          <div className="flex items-center justify-between text-sm font-medium text-indigo-900">
            <span>
              AI Pipeline: <strong className="capitalize">{jobStatus.status}</strong> — {jobStatus.stage}
            </span>
            <span>{jobStatus.progress}%</span>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-indigo-200">
            <div
              className="h-full bg-indigo-600 transition-all duration-300"
              style={{ width: `${jobStatus.progress}%` }}
            />
          </div>
        </div>
      )}
      {pollingError && (
        <p className="mt-2 text-sm text-amber-700" role="status">{pollingError}</p>
      )}

      {/* Upload CSV / Excel Box */}
      <form
        onSubmit={handleUpload}
        className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
            <UploadCloud className="h-6 w-6" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Upload Customer Feedback (CSV, XLSX, XLS)</h2>
            <p className="text-xs text-slate-500">
              Accepted format: <code>record_number</code>, <code>feedback_id</code>, <code>product_name</code>, <code>product_category</code>, <code>feedback_text</code>, <code>rating</code>, <code>sentiment_label</code>.
              <code>feedback_text</code> is required. The selected product is used; other columns are accepted but not imported. Sentiment is generated when you run AI Analysis.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            className="text-xs text-slate-600"
          />
          <button
            type="submit"
            disabled={!selectedFile || busy}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <FileSpreadsheet className="h-4 w-4" />
            <span>Upload File</span>
          </button>
        </div>
      </form>

      {uploadSummary && (
        <div className="mt-4 grid gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-900 sm:grid-cols-4">
          <div>Total Rows: <strong>{uploadSummary.total_rows}</strong></div>
          <div>Valid Reviews: <strong>{uploadSummary.valid_rows}</strong></div>
          <div>Exact Duplicates: <strong>{uploadSummary.exact_duplicates_count}</strong></div>
          <div>Invalid Excluded: <strong>{uploadSummary.invalid_rows_count}</strong></div>
        </div>
      )}

      {/* KPI Cards */}
      {analytics && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Valid Reviews (Denominator)</p>
            <p className="mt-1 text-2xl font-bold text-slate-900">{analytics.valid_reviews}</p>
            <p className="mt-1 text-[11px] text-slate-400">
              {analytics.total_reviews} uploaded · {analytics.invalid_records} invalid
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Unique Reviews / Customers</p>
            <p className="mt-1 text-2xl font-bold text-slate-900">{analytics.unique_reviews}</p>
            <p className="mt-1 text-[11px] text-slate-400">
              {analytics.exact_duplicates} exact dups · {analytics.distinct_customers} customers
            </p>
          </div>
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 shadow-sm">
            <p className="text-xs font-medium text-emerald-700">Positive</p>
            <p className="mt-1 text-2xl font-bold text-emerald-700">{analytics.positive_pct}%</p>
            <p className="mt-1 text-[11px] text-emerald-600">{analytics.positive_count} reviews</p>
          </div>
          <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-4 shadow-sm">
            <p className="text-xs font-medium text-rose-700">Negative</p>
            <p className="mt-1 text-2xl font-bold text-rose-700">{analytics.negative_pct}%</p>
            <p className="mt-1 text-[11px] text-rose-600">{analytics.negative_count} reviews</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-100/70 p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-600">Neutral / Mixed</p>
            <p className="mt-1 text-2xl font-bold text-slate-800">{analytics.neutral_pct}%</p>
            <p className="mt-1 text-[11px] text-slate-500">
              {analytics.neutral_count} reviews ({analytics.mixed_count} mixed)
            </p>
          </div>
        </div>
      )}

      {/* Charts */}
      {analytics && analytics.valid_reviews > 0 && (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-800">Sentiment Distribution</h3>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={85} label>
                    {pieData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-800">Aspect-Wise Sentiment Breakdown</h3>
            {aspectData.length === 0 ? (
              <p className="mt-12 text-center text-xs text-slate-400">Run AI Analysis to view aspect breakdown.</p>
            ) : (
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={aspectData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="aspect" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="positive" stackId="a" fill="#16a34a" />
                    <Bar dataKey="negative" stackId="a" fill="#dc2626" />
                    <Bar dataKey="neutral" stackId="a" fill="#64748b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="mt-8 border-b border-slate-200">
        <div className="flex flex-wrap gap-2">
          {TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`border-b-2 px-3.5 py-2.5 text-sm font-medium transition ${
                activeTab === tab
                  ? "border-indigo-600 text-indigo-600"
                  : "border-transparent text-slate-600 hover:text-slate-900"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      {["All", "Positive", "Negative", "Neutral", "Duplicate"].includes(activeTab) && (
        <div className="mt-5">
          <div className="mb-4 flex flex-wrap gap-3">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                placeholder="Filter by keyword..."
                value={keyword}
                onChange={(e) => setKeyword(e.target.value)}
                className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
              />
            </div>
            <select
              value={topicFilter}
              onChange={(e) => setTopicFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All Topics / Aspects</option>
              {availableTopics.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          {reviews.length === 0 ? (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              No reviews match this filter yet.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Customer</th>
                    <th className="px-4 py-3">Feedback</th>
                    <th className="px-4 py-3">Sentiment</th>
                    <th className="px-4 py-3">Aspects</th>
                    <th className="px-4 py-3">Count / Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {reviews.map((rev) => (
                    <tr key={rev.id} className="hover:bg-slate-50">
                      <td className="whitespace-nowrap px-4 py-3 text-xs font-medium text-slate-600">
                        {rev.external_customer_id || "-"}
                      </td>
                      <td className="px-4 py-3 text-slate-800">{rev.original_text}</td>
                      <td className="whitespace-nowrap px-4 py-3">
                        {rev.sentiment ? (
                          <span
                            className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                              rev.sentiment === "positive"
                                ? "bg-emerald-100 text-emerald-700"
                                : rev.sentiment === "negative"
                                ? "bg-rose-100 text-rose-700"
                                : "bg-slate-200 text-slate-700"
                            }`}
                          >
                            {rev.sentiment} ({Math.round((rev.confidence || 0) * 100)}%)
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400">Pending</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {(rev.aspects || []).map((a) => (
                            <span
                              key={a.aspect}
                              className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                            >
                              {a.aspect}: {a.sentiment}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-500">
                        {rev.is_exact_duplicate ? (
                          <span className="rounded bg-amber-100 px-2 py-0.5 font-medium text-amber-800">
                            Exact Duplicate
                          </span>
                        ) : (
                          <span>x{rev.occurrence_count}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {activeTab === "AI Grouped" && (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {groups.length === 0 ? (
            <div className="col-span-2 rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              No semantic clusters yet. Upload reviews and run AI analysis.
            </div>
          ) : (
            groups.map((grp) => (
              <div key={grp.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                    {grp.topic}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                      grp.sentiment === "positive"
                        ? "bg-emerald-100 text-emerald-700"
                        : grp.sentiment === "negative"
                        ? "bg-rose-100 text-rose-700"
                        : "bg-slate-200 text-slate-700"
                    }`}
                  >
                    {grp.sentiment}
                  </span>
                </div>
                <p className="mt-3 text-sm font-medium text-slate-800">{grp.common_summary}</p>
                <p className="mt-2 text-xs text-slate-500">
                  <strong>{grp.mention_count}</strong> total mentions ·{" "}
                  <strong>{grp.distinct_customer_count}</strong> distinct customers
                </p>
                {grp.sample_reviews?.length > 0 && (
                  <ul className="mt-3 space-y-1 border-t border-slate-100 pt-2 text-xs text-slate-600">
                    {grp.sample_reviews.slice(0, 3).map((s) => (
                      <li key={s.id}>• &quot;{s.original_text}&quot; (x{s.occurrence_count})</li>
                    ))}
                  </ul>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === "Product Insights" && (
        <div className="mt-5 space-y-6">
          {analytics?.ai_summary ? (
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50/60 p-6">
              <div className="flex items-center justify-between">
                <h3 className="flex items-center gap-2 text-base font-bold text-indigo-950">
                  <Sparkles className="h-5 w-5 text-indigo-600" />
                  <span>Grounded AI Executive Summary</span>
                </h3>
                <span className="rounded bg-white px-2.5 py-0.5 text-xs font-medium text-indigo-700">
                  Provider: {analytics.ai_summary.provider_used}
                </span>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-slate-800">
                {analytics.ai_summary.overall_summary}
              </p>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <div className="rounded-xl bg-white p-4">
                  <p className="text-xs font-bold uppercase text-emerald-700">Strengths</p>
                  <ul className="mt-2 space-y-1 text-xs text-slate-700">
                    {(analytics.ai_summary.positive_highlights || []).map((h, i) => (
                      <li key={i}>• {h}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-xl bg-white p-4">
                  <p className="text-xs font-bold uppercase text-rose-700">Key Concerns</p>
                  <ul className="mt-2 space-y-1 text-xs text-slate-700">
                    {(analytics.ai_summary.negative_highlights || []).map((h, i) => (
                      <li key={i}>• {h}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-xl bg-white p-4">
                  <p className="text-xs font-bold uppercase text-slate-600">Neutral / Specs</p>
                  <ul className="mt-2 space-y-1 text-xs text-slate-700">
                    {(analytics.ai_summary.neutral_highlights || []).map((h, i) => (
                      <li key={i}>• {h}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
              Run AI Analysis to generate summary and improvement recommendations.
            </div>
          )}

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-base font-bold text-slate-900">AI Business Improvement Recommendations</h3>
            {recommendations.length === 0 ? (
              <p className="mt-2 text-sm text-slate-500">No recommendations generated yet.</p>
            ) : (
              <div className="mt-4 space-y-3">
                {recommendations.map((rec) => (
                  <div key={rec.id} className="rounded-xl border border-slate-200 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-slate-900">{rec.topic}</span>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-500">{rec.evidence_mentions} mentions</span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${
                            rec.priority === "high"
                              ? "bg-rose-100 text-rose-700"
                              : rec.priority === "medium"
                              ? "bg-amber-100 text-amber-800"
                              : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {rec.priority}
                        </span>
                      </div>
                    </div>
                    <p className="mt-2 text-sm text-slate-700">{rec.recommendation_text}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === "Download Report" && (
        <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <h3 className="text-lg font-bold text-slate-900">Export Intelligence Reports</h3>
          <p className="mt-1 text-sm text-slate-600">
            Download full review-level sentiment &amp; aspect annotations (CSV) or an executive summary report (PDF).
          </p>
          <div className="mt-6 flex flex-wrap gap-4">
            <button
              onClick={() => handleDownload("csv")}
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800"
            >
              <Download className="h-4 w-4" />
              <span>Download CSV Report</span>
            </button>
            <button
              onClick={() => handleDownload("pdf")}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              <Download className="h-4 w-4" />
              <span>Download PDF Executive Report</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
