import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { BarChart3, LogOut, ShieldCheck, ShoppingBag, Building2 } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2 font-bold text-slate-900">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
            <BarChart3 className="h-5 w-5" />
          </div>
          <div>
            <span className="text-base tracking-tight">ReviewIQ</span>
            <span className="ml-1.5 hidden rounded bg-indigo-50 px-1.5 py-0.5 text-[11px] font-medium text-indigo-700 sm:inline">
              AI Intelligence
            </span>
          </div>
        </Link>

        <nav className="flex items-center gap-4 text-sm font-medium">
          <Link to="/customer" className="flex items-center gap-1 text-slate-600 hover:text-indigo-600">
            <ShoppingBag className="h-4 w-4" />
            <span>Explore Products</span>
          </Link>
          <Link to="/customer/compare" className="text-slate-600 hover:text-indigo-600">
            Compare
          </Link>

          {user?.role === "company" && (
            <Link to="/company" className="flex items-center gap-1 text-indigo-600 hover:text-indigo-700">
              <Building2 className="h-4 w-4" />
              <span>Company Panel</span>
            </Link>
          )}

          {user?.role === "admin" && (
            <>
              <Link to="/company" className="text-slate-600 hover:text-indigo-600">
                Company View
              </Link>
              <Link to="/admin" className="flex items-center gap-1 text-rose-600 hover:text-rose-700">
                <ShieldCheck className="h-4 w-4" />
                <span>Admin Panel</span>
              </Link>
            </>
          )}

          {user ? (
            <div className="flex items-center gap-3 border-l border-slate-200 pl-4">
              <div className="hidden text-right sm:block">
                <p className="text-xs font-semibold text-slate-800">{user.name}</p>
                <p className="text-[11px] capitalize text-slate-500">{user.role}</p>
              </div>
              <button
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Logout</span>
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2 border-l border-slate-200 pl-4">
              <Link to="/login" className="rounded-lg px-3 py-1.5 text-slate-700 hover:bg-slate-100">
                Login
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-700"
              >
                Sign Up
              </Link>
            </div>
          )}
        </nav>
      </div>
    </header>
  );
}
