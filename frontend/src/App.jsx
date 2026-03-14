/**
 * LBBS App Component — Role-Based Routing
 * ==========================================
 */

import { Routes, Route } from "react-router-dom";

// Layout components
import Navbar from "./components/layout/Navbar";

// Page components
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import DashboardPage from "./pages/DashboardPage";
import AdminUsersPage from "./pages/AdminUsersPage";
import NotFoundPage from "./pages/NotFoundPage";

// Auth components
import ProtectedRoute from "./components/auth/ProtectedRoute";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation bar — shown on ALL pages */}
      <Navbar />

      {/* Main content area */}
      <main className="container mx-auto px-4 py-8">
        <Routes>
          {/* ===== PUBLIC ROUTES ===== */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* ===== PROTECTED ROUTES ===== */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />

          {/* ===== ADMIN ROUTES ===== */}
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute>
                <AdminUsersPage />
              </ProtectedRoute>
            }
          />

          {/* ===== 404 CATCH-ALL ===== */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </div>
  );
}
