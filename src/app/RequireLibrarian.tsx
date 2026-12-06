import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from './contextHooks';

export function RequireLibrarian() {
  const { user, loading } = useAuth();
  if (loading) return <p role="status">Проверяем права…</p>;
  if (!user) return <Navigate replace to="/login" />;
  return user.role === 'librarian' ? <Outlet /> : <Navigate replace to="/books" />;
}
