import { useParams } from 'react-router-dom';
import { BookDetailsPage } from '../components/BookDetailsPage';
import { initialBooks } from '../data/books';
import { toLocalBook } from '../lib/books';
import { useWishlist } from '../lib/useWishlist';
import { EmptyState } from '../components/EmptyState';
import { useBooks } from '../features/books/hooks/useBooks';

const localBooks = initialBooks.map(toLocalBook);

export function BookDetailsRoute() {
  const { bookId = '' } = useParams();
  const wishlist = useWishlist(localBooks);
  const workKey = bookId.startsWith('OL') ? `/works/${bookId}` : null;
  const catalog = useBooks();
  const book = workKey ? null : (catalog.data ?? initialBooks).map(toLocalBook).find((item) => item.id === bookId) ?? null;
  if (!workKey && catalog.loading) return <p role="status">Загружаем книгу…</p>;
  if (!workKey && !book) return <EmptyState title="Книга не найдена" description="Книга удалена или адрес указан неверно." />;
  return <BookDetailsPage book={book} isWishlisted={book ? wishlist.ids.includes(book.id) : false} onToggleWishlist={wishlist.toggle} workKey={workKey} />;
}
