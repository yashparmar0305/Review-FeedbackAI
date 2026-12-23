import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, GitCompare } from "lucide-react";
import LoadingState from "../../components/LoadingState";
import LiveProductComparison from "../../components/LiveProductComparison";
import { useAuth } from "../../hooks/useAuth";

export default function CompareProductsPage() {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState label="Checking your account" />;
  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-12 text-center">
        <div className="rounded-2xl border border-indigo-100 bg-white p-8 shadow-sm">
          <h1 className="text-2xl font-bold text-slate-900">Sign in to compare products</h1>
          <p className="mt-2 text-sm text-slate-600">Sign in or create a customer account to compare mobile listings.</p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <Link to="/login?next=%2Fcustomer%2Fcompare" className="rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white">Sign in</Link>
            <Link to="/register?next=%2Fcustomer%2Fcompare" className="rounded-lg border border-indigo-200 px-4 py-2.5 text-sm font-semibold text-indigo-700">Create account</Link>
          </div>
        </div>
      </div>
    );
  }
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <Link to="/customer" className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:underline">
        <ArrowLeft className="h-4 w-4" /> Back to Search
      </Link>
      <div className="mt-4 flex items-center gap-2">
        <GitCompare className="h-6 w-6 text-indigo-600" />
        <h1 className="text-2xl font-bold text-slate-900">Side-by-Side Product Comparison</h1>
      </div>
      <p className="mt-1 text-sm text-slate-600">Search for two phones and compare their available details and offers.</p>
      <LiveProductComparison />
    </div>
  );
}
