/**
 * useAuth Hook — Authentication State Management
 * =================================================
 * Custom React hook that manages the current user's
 * authentication state throughout the application.
 *
 * Provides:
 * - user: The currently logged-in user object (or null)
 * - isAuthenticated: Boolean - is someone logged in?
 * - loading: Boolean - still checking auth state?
 * - login(): Authenticate and store JWT token
 * - logout(): Clear token and redirect to login
 * - hasRole(): Check if current user has a specific role
 *
 * HOW TO USE IN ANY COMPONENT:
 *   const { user, login, logout, hasRole } = useAuth();
 *
 *   // Check if user is admin
 *   if (hasRole('lbb_admin')) { ... }
 *
 *   // Login
 *   await login(username, password);
 *
 *   // Logout
 *   logout();
 */

import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

export function useAuth() {
  // ---------------------------------------------------------------
  // State: current user and loading status
  // ---------------------------------------------------------------
  // useState creates a variable that, when changed, causes the
  // component to re-render (update what's shown on screen).
  // Regular variables don't do this — only state variables.
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // useNavigate gives us the ability to redirect the user
  // to a different page programmatically (e.g., after login)
  const navigate = useNavigate();

  // ---------------------------------------------------------------
  // On mount: check if there's a stored user session
  // ---------------------------------------------------------------
  // useEffect runs code when the component first appears on screen.
  // Here we check: "Is there a saved login session in localStorage?"
  // If yes, restore it so the user stays logged in across page refreshes.
  useEffect(() => {
    const storedUser = localStorage.getItem("user");
    const token = localStorage.getItem("access_token");

    if (storedUser && token) {
      try {
        setUser(JSON.parse(storedUser));
      } catch {
        // Corrupted data — clear it
        localStorage.removeItem("user");
        localStorage.removeItem("access_token");
      }
    }

    setLoading(false);
  }, []); // Empty array [] means "run only once when component mounts"

  // ---------------------------------------------------------------
  // Login: Authenticate with backend and store JWT
  // ---------------------------------------------------------------
  // useCallback prevents this function from being recreated on
  // every render. It's a performance optimization.
  const login = useCallback(
    async (username, password) => {
      try {
        // FastAPI's OAuth2PasswordBearer expects form data, not JSON
        // This is a standard OAuth2 convention
        const formData = new URLSearchParams();
        formData.append("username", username);
        formData.append("password", password);

        const response = await api.post("/auth/login", formData, {
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
        });

        const { access_token, user: userData } = response.data;

        // Store token and user data in localStorage
        // (survives page refreshes and browser restarts)
        localStorage.setItem("access_token", access_token);
        localStorage.setItem("user", JSON.stringify(userData));
        setUser(userData);

        // Redirect to dashboard
        navigate("/dashboard");

        return { success: true };
      } catch (error) {
        const message =
          error.response?.data?.detail || "Login failed. Please try again.";
        return { success: false, error: message };
      }
    },
    [navigate]
  );

  // ---------------------------------------------------------------
  // Logout: Clear session and redirect
  // ---------------------------------------------------------------
  const logout = useCallback(() => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    setUser(null);
    navigate("/login");
  }, [navigate]);

  // ---------------------------------------------------------------
  // Role checking utility
  // ---------------------------------------------------------------
  // Accepts a single role string OR an array of roles
  // hasRole("lbb_admin") → true/false
  // hasRole(["lbb_admin", "it_support"]) → true if user has either
  const hasRole = useCallback(
    (role) => {
      if (!user) return false;
      if (Array.isArray(role)) {
        return role.includes(user.role);
      }
      return user.role === role;
    },
    [user]
  );

  // ---------------------------------------------------------------
  // Return everything components need
  // ---------------------------------------------------------------
  return {
    user,
    loading,
    isAuthenticated: !!user, // Converts user object to true/false
    login,
    logout,
    hasRole,
  };
}

