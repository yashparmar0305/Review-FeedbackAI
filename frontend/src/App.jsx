import React, { lazy, Suspense, useEffect } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import LoadingState from "./components/LoadingState";
import { AuthProvider } from "./hooks/useAuth";
import ProtectedRoute from "./components/ProtectedRoute";

const LoginPage = lazy(() => import("./pages/auth/LoginPage"));
const RegisterPage = lazy(() => import("./pages/auth/RegisterPage"));
const CompareProductsPage = lazy(() => import("./pages/customer/CompareProductsPage"));
const CustomerLiveProductPage = lazy(() => import("./pages/customer/CustomerLiveProductPage"));
const CustomerSearchPage = lazy(() => import("./pages/customer/CustomerSearchPage"));
const HomePage = lazy(() => import("./pages/HomePage"));

export default function App() {
  useEffect(() => {
    document.documentElement.classList.remove("dark");
    document.documentElement.style.colorScheme = "light";
    localStorage.removeItem("reviewiq-theme");
  }, []);

  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="app-shell min-h-screen bg-slate-50 text-slate-900 transition-colors duration-300">
          <Navbar />
          <main className="pb-16">
            <Suspense fallback={<LoadingState label="Loading this page" />}>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Customer Panel */}
              <Route path="/customer" element={<ProtectedRoute><CustomerSearchPage /></ProtectedRoute>} />
              <Route path="/customer/live-products/:id" element={<ProtectedRoute><CustomerLiveProductPage /></ProtectedRoute>} />
              <Route path="/customer/compare" element={<ProtectedRoute><CompareProductsPage /></ProtectedRoute>} />

              <Route path="*" element={<HomePage />} />
            </Routes>
            </Suspense>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
