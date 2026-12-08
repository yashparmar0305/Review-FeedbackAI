import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { BarChart3, LogOut, ShieldCheck, ShoppingBag, Building2, Sun, Moon, Menu, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../hooks/useAuth";

export default function Navbar({ darkMode, onToggleTheme }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <header className="site-header sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur-xl">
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

        <nav className="hidden items-center gap-4 text-sm font-medium lg:flex">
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
          <button onClick={onToggleTheme} className="theme-toggle rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100" aria-label={`Switch to ${darkMode ? "light" : "dark"} mode`} title={`Switch to ${darkMode ? "light" : "dark"} mode`}>
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </nav>
        <div className="flex items-center gap-2 lg:hidden">
          <button onClick={onToggleTheme} className="theme-toggle rounded-xl border border-slate-200 p-2 text-slate-600" aria-label={`Switch to ${darkMode ? "light" : "dark"} mode`}>
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button onClick={() => setMenuOpen((open) => !open)} className="rounded-xl border border-slate-200 p-2 text-slate-700" aria-label={menuOpen ? "Close navigation" : "Open navigation"}>
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>
      {menuOpen && <nav className="mobile-nav grid gap-1 border-t border-slate-200 px-4 py-3 text-sm font-medium lg:hidden">
        <Link onClick={() => setMenuOpen(false)} to="/customer" className="rounded-lg px-3 py-2 text-slate-700"><ShoppingBag className="mr-2 inline h-4 w-4" />Explore Products</Link>
        <Link onClick={() => setMenuOpen(false)} to="/customer/compare" className="rounded-lg px-3 py-2 text-slate-700">Compare</Link>
        {user?.role === "company" && <Link onClick={() => setMenuOpen(false)} to="/company" className="rounded-lg px-3 py-2 text-slate-700">Company Panel</Link>}
        {user?.role === "admin" && <><Link onClick={() => setMenuOpen(false)} to="/company" className="rounded-lg px-3 py-2 text-slate-700">Company View</Link><Link onClick={() => setMenuOpen(false)} to="/admin" className="rounded-lg px-3 py-2 text-slate-700">Admin Panel</Link></>}
        {user ? <button onClick={handleLogout} className="rounded-lg px-3 py-2 text-left text-slate-700"><LogOut className="mr-2 inline h-4 w-4" />Logout</button> : <div className="grid grid-cols-2 gap-2"><Link onClick={() => setMenuOpen(false)} to="/login" className="rounded-lg px-3 py-2 text-center text-slate-700">Login</Link><Link onClick={() => setMenuOpen(false)} to="/register" className="rounded-lg bg-indigo-600 px-3 py-2 text-center text-white">Sign Up</Link></div>}
      </nav>}
    </header>
  );
}
