import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, BarChart2, Package, Trash2, Upload } from "lucide-react";
import api, { API_BASE_URL } from "../../services/api";
import LoadingState from "../../components/LoadingState";

export default function CompanyDashboard() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    name: "",
    brand: "",
    category: "",
    description: "",
    product_link: "",
  });
  const [imageFile, setImageFile] = useState(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const fetchProducts = async () => {
    setLoading(true);
    try {
      const res = await api.get("/companies/products");
      setProducts(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load products.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const res = await api.post("/companies/products", form);
      const created = res.data;
      if (imageFile) {
        const fd = new FormData();
        fd.append("file", imageFile);
        await api.post(`/products/${created.id}/image`, fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      }
      setForm({ name: "", brand: "", category: "", description: "", product_link: "" });
      setImageFile(null);
      setShowForm(false);
      await fetchProducts();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not create product.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this product and all its reviews?")) return;
    try {
      await api.delete(`/products/${id}`);
      setProducts((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      setError(err.response?.data?.detail || "Delete failed.");
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Company Feedback Intelligence</h1>
          <p className="mt-1 text-sm text-slate-600">
            Add products, upload customer review CSV/Excel files, and explore AI-powered insights.
          </p>
        </div>
        <button
          onClick={() => setShowForm((s) => !s)}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          <span>{showForm ? "Close Form" : "Add Product"}</span>
        </button>
      </div>

      {error && (
        <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleCreate}
          className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-lg font-semibold text-slate-900">Add New Product</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-medium text-slate-700">Product Name *</label>
              <input
                type="text"
                required
                placeholder="Samsung Galaxy S25"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Brand *</label>
              <input
                type="text"
                required
                placeholder="Samsung"
                value={form.brand}
                onChange={(e) => setForm({ ...form, brand: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Category *</label>
              <input
                type="text"
                required
                placeholder="Smartphone"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-700">Product Link (optional)</label>
              <input
                type="url"
                placeholder="https://example.com/product"
                value={form.product_link}
                onChange={(e) => setForm({ ...form, product_link: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Product Image (optional)</label>
              <input
                type="file"
                accept=".png,.jpg,.jpeg,.webp"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>

          <div className="mt-4">
            <label className="block text-xs font-medium text-slate-700">Description</label>
            <textarea
              rows={2}
              placeholder="5G Android smartphone with AMOLED display..."
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="mt-4 flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {saving ? <span className="inline-flex items-center gap-2"><span className="loading-ring h-4 w-4" />Saving</span> : "Create Product"}
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <LoadingState label="Loading your products" />
      ) : products.length === 0 ? (
        <div className="mt-10 rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <Package className="mx-auto h-10 w-10 text-slate-400" />
          <h3 className="mt-3 text-base font-semibold text-slate-800">No products yet</h3>
          <p className="mt-1 text-sm text-slate-500">
            Click &quot;Add Product&quot; above to register your first product and upload customer feedback.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((product) => (
            <div
              key={product.id}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="inline-block rounded bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
                      {product.category}
                    </span>
                    <h3 className="mt-2 text-lg font-bold text-slate-900">{product.name}</h3>
                    <p className="text-xs font-medium text-slate-500">{product.brand}</p>
                  </div>
                  {product.image_url && (
                    <img
                      src={
                        product.image_url.startsWith("http")
                          ? product.image_url
                          : `${API_BASE_URL}${product.image_url}`
                      }
                      alt={product.name}
                      className="h-14 w-14 rounded-lg border border-slate-200 object-cover"
                    />
                  )}
                </div>
                {product.description && (
                  <p className="mt-3 line-clamp-2 text-sm text-slate-600">{product.description}</p>
                )}
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
                <Link
                  to={`/company/products/${product.id}`}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  <BarChart2 className="h-3.5 w-3.5" />
                  <span>Analytics &amp; Upload</span>
                </Link>
                <button
                  onClick={() => handleDelete(product.id)}
                  className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  title="Delete product"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
