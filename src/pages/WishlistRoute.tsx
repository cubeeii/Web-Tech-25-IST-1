import { initialBooks } from '../data/books';
import { toLocalBook } from '../lib/books';
import { useWishlist } from '../lib/useWishlist';
import { WishlistSummary } from '../components/WishlistSummary';

export function WishlistRoute() {
  const wishlist = useWishlist(initialBooks.map(toLocalBook));
  return <WishlistSummary books={wishlist.books} onToggleWishlist={wishlist.toggle} wishlistIds={wishlist.ids} />;
}
