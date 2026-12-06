import { NavLink, Outlet } from 'react-router-dom';
import { useWishlist } from '../lib/useWishlist';
import { initialBooks } from '../data/books';
import { toLocalBook } from '../lib/books';
import { SiteFooter } from '../components/SiteFooter';
import { useTheme } from './contextHooks';
import { Badge } from '../components/Badge';
import { useAuth } from './contextHooks';

const localBooks = initialBooks.map(toLocalBook);

export function Layout() {
  const wishlist = useWishlist(localBooks);
  const { theme, toggleTheme } = useTheme();
  const auth = useAuth();
  return <>
    <header className="site-header"><nav aria-label="Основная навигация">
      <NavLink to="/books" end>Каталог</NavLink>
      <NavLink to="/wishlist">Мой список <Badge tone="count">{wishlist.books.length}</Badge></NavLink>
      {auth.user ? <><span>{auth.user.full_name} · {auth.user.role}</span><button className="btn btn--secondary" onClick={auth.logout} type="button">Выйти</button></> : <><NavLink to="/login">Войти</NavLink><NavLink to="/register">Регистрация</NavLink></>}
      <button className="btn btn--secondary" onClick={toggleTheme} type="button">Тема: {theme === 'light' ? 'светлая' : 'тёмная'}</button>
    </nav></header>
    <main><Outlet /></main>
    <SiteFooter />
  </>;
}
