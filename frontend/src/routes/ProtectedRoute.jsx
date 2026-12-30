import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { LoadingState } from '../components/ui/States';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({ children, freelancerOnly = false }) {
  const { user, loading } = useAuth();
  const { pathname } = useLocation();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-cream-50">
        <LoadingState message="Checking session..." />
      </div>
    );
  }
  if (!user) {
    return <Navigate to={`/login?next=${encodeURIComponent(pathname)}`} replace />;
  }
  if (freelancerOnly && user.role === 'client') {
    return <Navigate to="/dashboard" replace />;
  }
  return children;
}
