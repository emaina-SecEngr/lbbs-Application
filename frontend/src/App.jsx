import { Routes, Route } from "react-router-dom";

import Navbar from "./components/layout/Navbar";

import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import DashboardPage from "./pages/DashboardPage";
import AdminUsersPage from "./pages/AdminUsersPage";
import AdminEventsPage from "./pages/AdminEventsPage";
import AdminSchoolsPage from "./pages/AdminSchoolsPage";
import AdminDonationsPage from "./pages/AdminDonationsPage";
import AdminSurveysPage from "./pages/AdminSurveysPage";
import AdminVolunteersPage from "./pages/AdminVolunteersPage";
import NotFoundPage from "./pages/NotFoundPage";

import ProtectedRoute from "./components/auth/ProtectedRoute";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />

      <main className="container mx-auto px-4 py-8">
        <Routes>
          {/* ===== PUBLIC ROUTES ===== */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />

          {/* ===== PROTECTED ROUTES ===== */}
          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />

          {/* ===== ADMIN ROUTES ===== */}
          <Route path="/admin/users" element={<ProtectedRoute><AdminUsersPage /></ProtectedRoute>} />
          <Route path="/admin/events" element={<ProtectedRoute><AdminEventsPage /></ProtectedRoute>} />
          <Route path="/admin/schools" element={<ProtectedRoute><AdminSchoolsPage /></ProtectedRoute>} />
          <Route path="/admin/volunteers" element={<ProtectedRoute><AdminVolunteersPage /></ProtectedRoute>} />
          <Route path="/admin/donations" element={<ProtectedRoute><AdminDonationsPage /></ProtectedRoute>} />
          <Route path="/admin/surveys" element={<ProtectedRoute><AdminSurveysPage /></ProtectedRoute>} />

          {/* ===== 404 CATCH-ALL ===== */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </div>
  );
}
