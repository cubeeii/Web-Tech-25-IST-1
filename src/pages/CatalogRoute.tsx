import { useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CatalogPage } from '../components/CatalogPage';
import { initialBooks } from '../data/books';
import { filterBooks, toLocalBook } from '../lib/books';
import { useCatalogSearch } from '../lib/useCatalogSearch';
import { useWishlist } from '../lib/useWishlist';
import type { BookFilters, Genre, SortOption } from '../types';
import { useBooks } from '../features/books/hooks/useBooks';
import { useAuth } from '../app/contextHooks';

const localBooks = initialBooks.map(toLocalBook);

export function CatalogRoute() {
  const [params, setParams] = useSearchParams();
  const { user } = useAuth();
  const rawGenre = params.get('genre') ?? '';
  const rawSort = params.get('sort') ?? 'title';
  const filters: BookFilters = {
    search: params.get('q') ?? '',
    genre: (['Программирование', 'Фантастика', 'Классика', 'Фэнтези', 'Сказка'] as string[]).includes(rawGenre) ? rawGenre as Genre : '',
    sortBy: (['title', 'year', 'rating'] as string[]).includes(rawSort) ? rawSort as SortOption : 'title',
    onlyAvailable: params.get('available') === '1'
  };
  const page = Math.max(1, Number(params.get('page')) || 1);
  const wishlist = useWishlist(localBooks);
  const search = useCatalogSearch(filters.search, filters.genre, page);
  const catalog = useBooks();
  const availableBooks = useMemo(() => (catalog.data ?? initialBooks).map(toLocalBook), [catalog.data]);
  const localResults = filterBooks(availableBooks, filters);
  const updateFilters = (updates: Partial<BookFilters>) => {
    const next = new URLSearchParams(params);
    if ('search' in updates) { if (updates.search) next.set('q', updates.search); else next.delete('q'); }
    if ('genre' in updates) { if (updates.genre) next.set('genre', updates.genre); else next.delete('genre'); }
    if ('sortBy' in updates) {
      if (updates.sortBy === 'title') next.delete('sort');
      else if (updates.sortBy) next.set('sort', updates.sortBy);
    }
    if ('onlyAvailable' in updates) { if (updates.onlyAvailable) next.set('available', '1'); else next.delete('available'); }
    if ('search' in updates || 'genre' in updates) next.delete('page');
    setParams(next);
  };
  const reset = () => setParams({});
  return <>{user?.role === 'librarian' && <div className="catalog-actions"><Link className="btn" to="/books/new">Добавить книгу</Link></div>}<CatalogPage filters={filters} localBooks={localResults} onFiltersChange={updateFilters} onPageChange={(nextPage) => setParams((current) => { const next = new URLSearchParams(current); next.set('page', String(nextPage)); return next; })} onResetFilters={reset} onToggleWishlist={wishlist.toggle} page={page} search={search} wishlistBooks={wishlist.books} wishlistIds={wishlist.ids} /></>;
}
