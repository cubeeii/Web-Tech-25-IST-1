import { initialBooks } from '../data/books';
import type { LocalBookRecord } from '../types';

const STORAGE_KEY = 'booknest_custom_books';

export class HttpError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly fields: Record<string, string> = {}
  ) {
    super(message);
    this.name = 'HttpError';
  }
}

function readCustomBooks(): LocalBookRecord[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]');
    return Array.isArray(value) ? value as LocalBookRecord[] : [];
  } catch {
    return [];
  }
}

function writeCustomBooks(books: LocalBookRecord[]): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(books));
}

export async function listBooks(signal?: AbortSignal): Promise<LocalBookRecord[]> {
  await Promise.resolve();
  if (signal?.aborted) throw new DOMException('Request aborted', 'AbortError');
  return [...initialBooks, ...readCustomBooks()];
}

export async function getBook(id: number, signal?: AbortSignal): Promise<LocalBookRecord> {
  const books = await listBooks(signal);
  const book = books.find((item) => item.id === id);
  if (!book) throw new HttpError('Книга не найдена.', 404);
  return book;
}

export type BookInput = Omit<LocalBookRecord, 'id'> & { isbn: string; pages: number };

export async function saveBook(input: BookInput, id?: number): Promise<LocalBookRecord> {
  await new Promise((resolve) => window.setTimeout(resolve, 250));
  if (input.title.toLocaleLowerCase() === 'серверная ошибка') {
    throw new HttpError('Сервер отклонил данные. Исправьте отмеченные поля.', 422, {
      title: 'Это название отклонено тестовым сервером.',
      author: 'Укажите автора в соответствии с каталогом.'
    });
  }
  const customBooks = readCustomBooks();
  if (customBooks.some((book) => book.title.toLocaleLowerCase() === input.title.toLocaleLowerCase() && book.id !== id)) {
    throw new HttpError('Книга с таким названием уже есть.', 409, { title: 'Книга с таким названием уже существует.' });
  }
  const record: LocalBookRecord = { ...input, id: id ?? Date.now() };
  writeCustomBooks(id
    ? customBooks.map((book) => book.id === id ? record : book)
    : [...customBooks, record]);
  return record;
}
