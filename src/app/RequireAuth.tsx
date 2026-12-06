import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from './contextHooks';

export function RequireAuth() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p role="status">Проверяем вход…</p>;
  return user ? <Outlet /> : <Navigate replace state={{ from: location }} to="/login" />;
}
