/**
 * LBBS App Component — Role-Based Routing
 * ==========================================
 * Defines all application routes and protects them based on
 * user roles (ConOps Section 5.1).
 *
 * ROUTING STRUCTURE:
 *   /                    → Landing page (public)
 *   /login               → Login page (public)
 *   /register            → Account request page (public)
 *   /dashboard           → Role-aware dashboard (protected)
 *
 * FUTURE SPRINT ROUTES (will be added later):
 *   /admin/events        → Manage events (LBB Admin only)
 *   /admin/reports       → Generate reports (LBB Admin only)
 *   /school/register     → Register for events (School Admin)
 *   /volunteer/events    → Browse events (Volunteer)
 */

import { Routes, Route } from "react-router-dom";

// Layout components
import Navbar from "./components/layout/Navbar";

// Page components
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import DashboardPage from "./pages/DashboardPage";
import NotFoundPage from "./pages/NotFoundPage";

// Auth components
import ProtectedRoute from "./components/auth/ProtectedRoute";

/**
 * Main Application Component
 *
 * HOW ROUTING WORKS:
 * React Router looks at the current URL and renders the
 * matching <Route>. Only ONE route matches at a time.
 *
 * Example:
 *   URL is "/login" → LoginPage renders
 *   URL is "/dashboard" → ProtectedRoute checks auth → DashboardPage renders
 *   URL is "/xyz" → No match → NotFoundPage renders (the * catch-all)
 */
export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navigation bar — shown on ALL pages */}
      <Navbar />

      {/* Main content area */}
      <main className="container mx-auto px-4 py-8">
        <Routes>
          {/* ===== PUBLIC ROUTES ===== */}
          {/* Anyone can see these — no login required */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* ===== PROTECTED ROUTES ===== */}
          {/* Must be logged in to see these */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />

          {/*
            Future sprint routes will be added here:

            <Route path="/admin/*" element={
              <ProtectedRoute allowedRoles={["lbb_admin", "it_support"]}>
                <AdminRoutes />
              </ProtectedRoute>
            } />

            <Route path="/school/*" element={
              <ProtectedRoute allowedRoles={["school_admin", "lbb_admin"]}>
                <SchoolRoutes />
              </ProtectedRoute>
            } />

            <Route path="/volunteer/*" element={
              <ProtectedRoute allowedRoles={["volunteer", "lbb_admin"]}>
                <VolunteerRoutes />
              </ProtectedRoute>
            } />
          */}

          {/* ===== 404 CATCH-ALL ===== */}
          {/* If no route above matches, show 404 page */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
    </div>
  );
}

