import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from './contextHooks';

export function RequireAuth() {
  const { user } = useAuth();
  const location = useLocation();
  return user ? <Outlet /> : <Navigate replace state={{ from: location }} to="/login" />;
}
