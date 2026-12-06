import { useCallback, useEffect, useMemo, useSyncExternalStore } from 'react';
import type { Book } from '../types';

function isBook(value: unknown): value is Book {
  if (typeof value !== 'object' || value === null) return false;
  const candidate = value as Partial<Book>;
  return typeof candidate.id === 'string' &&
    typeof candidate.title === 'string' &&
    typeof candidate.author === 'string' &&
    (candidate.source === 'local' || candidate.source === 'openLibrary');
}

function readWishlist(localBooks: Book[]): Book[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem('booknest_wishlist') ?? '[]');
    if (!Array.isArray(saved)) throw new TypeError('Список желаемого должен быть массивом.');
    if (saved.every((item): item is string | number => typeof item === 'string' || typeof item === 'number')) {
      return saved
        .map(String)
        .map((id) => localBooks.find((book) => book.id === id))
        .filter((book): book is Book => book !== undefined);
    }
    return saved.filter(isBook);
  } catch (error) {
    console.error('Не удалось прочитать список желаемого:', error);
    return [];
  }
}

export interface WishlistState {
  books: Book[];
  ids: string[];
  toggle: (book: Book) => void;
}

let wishlistStore: Book[] | null = null;
const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function getWishlistSnapshot(): Book[] {
  return wishlistStore ?? [];
}

function updateWishlist(next: Book[]): void {
  wishlistStore = next;
  try {
    localStorage.setItem('booknest_wishlist', JSON.stringify(next));
  } catch (error) {
    console.error('Не удалось сохранить список желаемого:', error);
  }
  listeners.forEach((listener) => listener());
}

export function useWishlist(localBooks: Book[]): WishlistState {
  if (wishlistStore === null) wishlistStore = readWishlist(localBooks);
  const books = useSyncExternalStore(subscribe, getWishlistSnapshot, getWishlistSnapshot);
  const ids = useMemo(() => books.map((book) => book.id), [books]);

  useEffect(() => {
    const syncStorage = (event: StorageEvent) => {
      if (event.key !== 'booknest_wishlist') return;
      try {
        const stored: unknown = JSON.parse(event.newValue ?? '[]');
        if (Array.isArray(stored)) {
          wishlistStore = stored.filter(isBook);
          listeners.forEach((listener) => listener());
        }
      } catch { /* Ignore malformed external storage updates. */ }
    };
    window.addEventListener('storage', syncStorage);
    return () => window.removeEventListener('storage', syncStorage);
  }, []);

  const toggle = useCallback((book: Book) => {
    const current = getWishlistSnapshot();
    updateWishlist(current.some((item) => item.id === book.id)
      ? current.filter((item) => item.id !== book.id)
      : [...current, book]);
  }, []);

  return { books, ids, toggle };
}
