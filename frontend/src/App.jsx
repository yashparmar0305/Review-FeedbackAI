import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./hooks/useAuth";
import AdminDashboard from "./pages/admin/AdminDashboard";
import LoginPage from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";
import CompanyDashboard from "./pages/company/CompanyDashboard";
import ProductAnalyticsPage from "./pages/company/ProductAnalyticsPage";
import CompareProductsPage from "./pages/customer/CompareProductsPage";
import CustomerProductPage from "./pages/customer/CustomerProductPage";
import CustomerLiveProductPage from "./pages/customer/CustomerLiveProductPage";
import CustomerSearchPage from "./pages/customer/CustomerSearchPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="min-h-screen bg-slate-50">
          <Navbar />
          <main className="pb-16">
            <Routes>
              <Route path="/" element={<Navigate to="/customer" replace />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Customer Panel */}
              <Route path="/customer" element={<CustomerSearchPage />} />
              <Route path="/customer/products/:id" element={<CustomerProductPage />} />
              <Route path="/customer/live-products/:id" element={<CustomerLiveProductPage />} />
              <Route path="/customer/compare" element={<CompareProductsPage />} />

              {/* Company Panel */}
              <Route
                path="/company"
                element={
                  <ProtectedRoute roles={["company", "admin"]}>
                    <CompanyDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/company/products/:id"
                element={
                  <ProtectedRoute roles={["company", "admin"]}>
                    <ProductAnalyticsPage />
                  </ProtectedRoute>
                }
              />

              {/* Admin Panel */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute roles={["admin"]}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
