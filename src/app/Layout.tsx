import { NavLink, Outlet } from 'react-router-dom';
import { useWishlist } from '../lib/useWishlist';
import { initialBooks } from '../data/books';
import { toLocalBook } from '../lib/books';
import { SiteFooter } from '../components/SiteFooter';
import { useTheme } from './contextHooks';
import { Badge } from '../components/Badge';

const localBooks = initialBooks.map(toLocalBook);

export function Layout() {
  const wishlist = useWishlist(localBooks);
  const { theme, toggleTheme } = useTheme();
  return <>
    <header className="site-header"><nav aria-label="Основная навигация">
      <NavLink to="/books" end>Каталог</NavLink>
      <NavLink to="/wishlist">Мой список <Badge tone="count">{wishlist.books.length}</Badge></NavLink>
      <NavLink to="/login">Войти</NavLink>
      <button className="btn btn--secondary" onClick={toggleTheme} type="button">Тема: {theme === 'light' ? 'светлая' : 'тёмная'}</button>
    </nav></header>
    <main><Outlet /></main>
    <SiteFooter />
  </>;
}
