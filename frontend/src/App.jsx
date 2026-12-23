import React, { lazy, Suspense, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import LoadingState from "./components/LoadingState";
import { AuthProvider } from "./hooks/useAuth";

const LoginPage = lazy(() => import("./pages/auth/LoginPage"));
const RegisterPage = lazy(() => import("./pages/auth/RegisterPage"));
const CompareProductsPage = lazy(() => import("./pages/customer/CompareProductsPage"));
const CustomerLiveProductPage = lazy(() => import("./pages/customer/CustomerLiveProductPage"));
const CustomerSearchPage = lazy(() => import("./pages/customer/CustomerSearchPage"));

export default function App() {
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem("reviewiq-theme");
    return saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  });

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    document.documentElement.style.colorScheme = darkMode ? "dark" : "light";
    localStorage.setItem("reviewiq-theme", darkMode ? "dark" : "light");
  }, [darkMode]);

  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="app-shell min-h-screen bg-slate-50 text-slate-900 transition-colors duration-300">
          <Navbar darkMode={darkMode} onToggleTheme={() => setDarkMode((value) => !value)} />
          <main className="pb-16">
            <Suspense fallback={<LoadingState label="Loading this page" />}>
            <Routes>
              <Route path="/" element={<Navigate to="/customer" replace />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Customer Panel */}
              <Route path="/customer" element={<CustomerSearchPage />} />
              <Route path="/customer/live-products/:id" element={<CustomerLiveProductPage />} />
              <Route path="/customer/compare" element={<CompareProductsPage />} />

              <Route path="*" element={<Navigate to="/customer" replace />} />
            </Routes>
            </Suspense>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
