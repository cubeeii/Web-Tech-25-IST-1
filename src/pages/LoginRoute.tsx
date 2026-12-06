import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../app/contextHooks';

export function LoginRoute() {
  const { user, loginDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const destination = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? '/wishlist';
  return <section className="form-page"><h1>Вход в BookNest</h1><p>Демонстрационный вход для защищённого списка желаемого. Авторизация подключается в лабораторной №9.</p>
    {user ? <p role="status">Вы вошли как {user.name}.</p> : <button className="btn" onClick={() => { loginDemo(); navigate(destination, { replace: true }); }} type="button">Войти как читатель</button>}
  </section>;
}
