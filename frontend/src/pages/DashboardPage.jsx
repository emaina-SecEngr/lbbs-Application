/**
 * Dashboard Page — Role-Aware Landing Page
 * ============================================
 * After login, every user lands here. The content changes
 * based on the user's role:
 *
 * LBB Admin:     Metrics overview, pending approvals, upcoming events
 * School Admin:  Upcoming events, registration status
 * Volunteer:     Upcoming events, my classes
 *
 * Placeholder data is used for Sprint 0. Real data will be
 * fetched from the API starting in Sprint 1.
 */

import { useAuth } from "../hooks/useAuth";
import {
  Calendar,
  Users,
  School,
  DollarSign,
  Clock,
  CheckCircle,
  AlertCircle,
} from "lucide-react";

// ---------------------------------------------------------------
// Admin Dashboard — full program overview
// ---------------------------------------------------------------
function AdminDashboard({ user }) {
  // Placeholder metrics — will be replaced with API calls in Sprint 5
  const metrics = [
    { label: "Upcoming Events", value: "—", icon: Calendar, color: "text-blue-600" },
    { label: "Active Volunteers", value: "—", icon: Users, color: "text-green-600" },
    { label: "Registered Schools", value: "—", icon: School, color: "text-purple-600" },
    { label: "Total Donations", value: "—", icon: DollarSign, color: "text-amber-600" },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Welcome back, {user.first_name}!
        </h1>
        <p className="text-gray-500">LBB Program Administrator Dashboard</p>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <div key={metric.label} className="card">
              <div className="flex items-center space-x-3">
                <Icon className={metric.color} size={24} />
                <div>
                  <p className="text-2xl font-bold text-gray-900">
                    {metric.value}
                  </p>
                  <p className="text-sm text-gray-500">{metric.label}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Quick action cards */}
      <div className="grid md:grid-cols-2 gap-6">
        {/* Pending Approvals */}
        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <AlertCircle className="text-amber-500" size={20} />
            <h3 className="font-semibold text-gray-900">Pending Approvals</h3>
          </div>
          <p className="text-gray-500 text-sm">
            New account requests will appear here for your review.
          </p>
          <p className="text-xs text-gray-400 mt-2">
            Coming in Sprint 1 — User Management API
          </p>
        </div>

        {/* Upcoming Events */}
        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <Clock className="text-blue-500" size={20} />
            <h3 className="font-semibold text-gray-900">Upcoming Events</h3>
          </div>
          <p className="text-gray-500 text-sm">
            Next scheduled LBB events will appear here.
          </p>
          <p className="text-xs text-gray-400 mt-2">
            Coming in Sprint 2 — Event Scheduling API
          </p>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------
// School Admin Dashboard — school-specific view
// ---------------------------------------------------------------
function SchoolDashboard({ user }) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Welcome, {user.first_name}!
        </h1>
        <p className="text-gray-500">School Administrator Dashboard</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <Calendar className="text-blue-500" size={20} />
            <h3 className="font-semibold text-gray-900">Upcoming Events</h3>
          </div>
          <p className="text-gray-500 text-sm">
            Events your school is registered for will appear here.
          </p>
          <p className="text-xs text-gray-400 mt-2">
            Coming in Sprint 3 — School Registration
          </p>
        </div>

        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <CheckCircle className="text-green-500" size={20} />
            <h3 className="font-semibold text-gray-900">Registration Status</h3>
          </div>
          <p className="text-gray-500 text-sm">
            Your event registration details and confirmations.
          </p>
          <p className="text-xs text-gray-400 mt-2">
            Coming in Sprint 3 — School Registration
          </p>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------
// Volunteer Dashboard — personal schedule view
// ---------------------------------------------------------------
function VolunteerDashboard({ user }) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">
          Welcome, {user.first_name}!
        </h1>
        <p className="text-gray-500">Volunteer Dashboard</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <Calendar className="text-blue-500" size={20} />
            <h3 className="font-semibold text-gray-900">My Upcoming Events</h3>
          </div>
          <p className="text-gray-500 text-sm">
            Events you've signed up for will appear here.
          </p>
          <p className="text-xs text-gray-400 mt-2">
            Coming in Sprint 2 — Event Scheduling
          </p>
        </div>

        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <School className="text-purple-500" size={20} />
            <h3 className="font-semibold text-gray-900">My Classes</h3>
          </div>
          <p className="text-gray-500 text-sm">
            Life skills classes you lead will appear here.
          </p>
          <p className="text-xs text-gray-400 mt-2">
            Coming in Sprint 4 — Volunteer Management
          </p>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------
// Main Dashboard — renders the right sub-dashboard based on role
// ---------------------------------------------------------------
export default function DashboardPage() {
  const { user } = useAuth();

  // Route to the correct dashboard based on role
  if (user?.role === "lbb_admin" || user?.role === "it_support") {
    return <AdminDashboard user={user} />;
  }

  if (user?.role === "school_admin") {
    return <SchoolDashboard user={user} />;
  }

  if (user?.role === "volunteer") {
    return <VolunteerDashboard user={user} />;
  }

  // Fallback (should never happen if roles are set correctly)
  return (
    <div className="text-center py-12">
      <p className="text-gray-500">Unknown role. Please contact an administrator.</p>
    </div>
  );
}




