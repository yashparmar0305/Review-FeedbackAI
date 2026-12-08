import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import api from "../../services/api";
import LoadingState from "../../components/LoadingState";

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [products, setProducts] = useState([]);
  const [requests, setRequests] = useState([]);
  const [tab, setTab] = useState("users");
  const [loading, setLoading] = useState(true);

  const loadAdminData = async () => {
    setLoading(true);
    try {
      const [sRes, uRes, pRes, rRes] = await Promise.all([
        api.get("/admin/stats"),
        api.get("/admin/users"),
        api.get("/admin/products"),
        api.get("/admin/product-requests"),
      ]);
      setStats(sRes.data);
      setUsers(uRes.data);
      setProducts(pRes.data);
      setRequests(rRes.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAdminData();
  }, []);

  const toggleUserStatus = async (u) => {
    await api.patch(`/admin/users/${u.id}/status`, { is_active: !u.is_active });
    await loadAdminData();
  };

  const toggleProductStatus = async (p) => {
    const nextStatus = p.status === "active" ? "hidden" : "active";
    await api.patch(`/admin/products/${p.id}/status`, { status: nextStatus });
    await loadAdminData();
  };

  const updateRequestStatus = async (id, status) => {
    await api.patch(`/admin/product-requests/${id}`, { status });
    await loadAdminData();
  };

  if (loading && !stats) {
    return <LoadingState label="Loading the admin panel" />;
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex items-center gap-2.5">
        <ShieldCheck className="h-7 w-7 text-rose-600" />
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Admin Moderation &amp; Platform Console</h1>
          <p className="text-sm text-slate-500">Manage users, companies, products, and customer product requests.</p>
        </div>
      </div>

      {stats && (
        <div className="mt-6 grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
          {[
            ["Users", stats.total_users],
            ["Companies", stats.total_companies],
            ["Products", stats.total_products],
            ["Active Products", stats.active_products],
            ["Reviews", stats.total_reviews],
            ["Pending Requests", stats.pending_requests],
          ].map(([label, val]) => (
            <div key={label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-medium text-slate-500">{label}</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{val}</p>
            </div>
          ))}
        </div>
      )}

      <div className="mt-8 flex gap-3 border-b border-slate-200">
        {[
          ["users", "Users & Companies"],
          ["products", "Products"],
          ["requests", "Customer Product Requests"],
        ].map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`border-b-2 px-4 py-2.5 text-sm font-medium ${
              tab === key
                ? "border-indigo-600 text-indigo-600"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "users" && (
        <div className="mt-5 overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role / Company</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">{u.name}</td>
                  <td className="px-4 py-3 text-slate-600">{u.email}</td>
                  <td className="px-4 py-3 text-xs">
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold capitalize">{u.role}</span>
                    {u.company_name && <span className="ml-2 text-slate-600">({u.company_name})</span>}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        u.is_active ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700"
                      }`}
                    >
                      {u.is_active ? "Active" : "Suspended"}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {u.role !== "admin" && (
                      <button
                        onClick={() => toggleUserStatus(u)}
                        className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        {u.is_active ? "Suspend" : "Activate"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "products" && (
        <div className="mt-5 overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Company</th>
                <th className="px-4 py-3">Reviews</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {products.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {p.name} <span className="text-xs text-slate-500">({p.brand})</span>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{p.company_name || "-"}</td>
                  <td className="px-4 py-3 text-slate-600">{p.review_count}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                        p.status === "active" ? "bg-emerald-100 text-emerald-700" : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {p.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => toggleProductStatus(p)}
                      className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      {p.status === "active" ? "Hide" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "requests" && (
        <div className="mt-5 space-y-3">
          {requests.length === 0 ? (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              No product requests submitted yet.
            </div>
          ) : (
            requests.map((r) => (
              <div
                key={r.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div>
                  <h3 className="font-bold text-slate-900">{r.product_name}</h3>
                  <p className="text-xs text-slate-500">
                    {r.brand || "Any Brand"} · {r.category || "General"} · Requested by {r.user_name} ({r.user_email})
                  </p>
                  {r.notes && <p className="mt-1 text-xs text-slate-600">{r.notes}</p>}
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold capitalize text-slate-700">
                    {r.status}
                  </span>
                  {r.status === "pending" && (
                    <>
                      <button
                        onClick={() => updateRequestStatus(r.id, "approved")}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        Approve &amp; Add
                      </button>
                      <button
                        onClick={() => updateRequestStatus(r.id, "rejected")}
                        className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                      >
                        Reject
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
