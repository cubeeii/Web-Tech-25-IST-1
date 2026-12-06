import { zodResolver } from '@hookform/resolvers/zod';
import { useCallback, useEffect } from 'react';
import { useForm, type UseFormRegister } from 'react-hook-form';
import { z } from 'zod';
import { useNavigate, useParams } from 'react-router-dom';
import { HttpError, getBook, saveBook } from '../../api/catalog';
import { useFetch } from '../../shared/hooks/useFetch';
import type { Genre } from '../../types';

const genres = ['Программирование', 'Фантастика', 'Классика', 'Фэнтези', 'Сказка'] as const;
const bookSchema = z.object({
  title: z.string().trim().min(2, 'Введите название (не менее 2 символов).').max(120, 'Не более 120 символов.'),
  author: z.string().trim().min(2, 'Введите имя автора.').max(80, 'Не более 80 символов.'),
  year: z.coerce.number().int().min(1000, 'Год должен быть не ранее 1000.').max(new Date().getFullYear(), 'Год не может быть в будущем.'),
  genre: z.enum(genres),
  rating: z.coerce.number().min(0, 'Рейтинг от 0 до 5.').max(5, 'Рейтинг от 0 до 5.'),
  available: z.boolean(),
  isbn: z.string().regex(/^(?:\d{10}|\d{13})$/, 'ISBN должен содержать 10 или 13 цифр.'),
  isbnConfirmation: z.string(),
  pages: z.coerce.number().int().min(1, 'Укажите число страниц.')
}).refine((values) => values.isbn === values.isbnConfirmation, { path: ['isbnConfirmation'], message: 'Значения ISBN должны совпадать.' });

type FormValues = z.infer<typeof bookSchema>;
type FormInput = z.input<typeof bookSchema>;
const defaultValues: FormInput = { title: '', author: '', year: new Date().getFullYear(), genre: 'Классика', rating: 4, available: true, isbn: '', isbnConfirmation: '', pages: 200 };

export function BookForm() {
  const { bookId } = useParams();
  const id = bookId ? Number(bookId) : undefined;
  const request = useCallback((signal: AbortSignal) => id ? getBook(id, signal) : Promise.resolve(null), [id]);
  const existing = useFetch(request);
  const navigate = useNavigate();
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm<FormInput, unknown, FormValues>({ resolver: zodResolver(bookSchema), defaultValues });

  useEffect(() => {
    if (!existing.data) return;
    const isbn = existing.data.isbn ?? '9780000000002';
    reset({ ...defaultValues, ...existing.data, genre: existing.data.genre as Genre, isbn, isbnConfirmation: isbn, pages: existing.data.pages ?? 200 });
  }, [existing.data, reset]);

  if (id && existing.loading) return <p role="status">Загружаем книгу…</p>;
  if (id && (existing.error || !existing.data)) return <p role="alert">Книга не найдена. Вернитесь в каталог и попробуйте ещё раз.</p>;

  const onSubmit = async (values: FormValues) => {
    try {
      const { title, author, year, genre, rating, available, isbn, pages } = values;
      const record = await saveBook({ title, author, year, genre, rating, available, isbn, pages }, id);
      navigate(`/books/${record.id}`);
    } catch (error) {
      if (error instanceof HttpError && error.status === 422) {
        Object.entries(error.fields).forEach(([field, message]) => setError(field as keyof FormValues, { type: 'server', message }));
      } else if (error instanceof HttpError && error.status === 409) {
        setError('title', { type: 'server', message: error.fields.title ?? error.message });
      } else {
        setError('root.server', { type: 'server', message: error instanceof Error ? error.message : 'Не удалось сохранить книгу.' });
      }
    }
  };

  const fields: Array<{ name: keyof FormValues; label: string; type?: string }> = [
    { name: 'title', label: 'Название' }, { name: 'author', label: 'Автор' }, { name: 'year', label: 'Год издания', type: 'number' },
    { name: 'isbn', label: 'ISBN' }, { name: 'isbnConfirmation', label: 'Повторите ISBN' }, { name: 'pages', label: 'Количество страниц', type: 'number' }, { name: 'rating', label: 'Рейтинг (0–5)', type: 'number' }
  ];
  return <section className="form-page"><h1>{id ? 'Редактирование книги' : 'Новая книга'}</h1>
    <form noValidate onSubmit={handleSubmit(onSubmit)}>
      {fields.slice(0, 3).map((field) => <Field key={field.name} {...field} error={errors[field.name]?.message} register={register} />)}
      <label htmlFor="genre">Жанр</label><select id="genre" aria-describedby={errors.genre ? 'genre-error' : undefined} aria-invalid={Boolean(errors.genre)} {...register('genre')}>{genres.map((genre) => <option key={genre}>{genre}</option>)}</select>{errors.genre && <p id="genre-error" role="alert">{errors.genre.message}</p>}
      {fields.slice(3).map((field) => <Field key={field.name} {...field} error={errors[field.name]?.message} register={register} />)}
      <label className="checkbox-field"><input type="checkbox" {...register('available')} /> Доступна в библиотеке</label>
      {errors.root?.server && <p role="alert">{errors.root.server.message}</p>}
      <button className="btn" disabled={isSubmitting} type="submit">{isSubmitting ? 'Сохраняем…' : 'Сохранить книгу'}</button>
    </form>
    <p className="form-hint">Название «Серверная ошибка» демонстрирует HTTP 422; повтор названия книги — HTTP 409.</p>
  </section>;
}

function Field({ name, label, type, error, register }: { name: keyof FormInput; label: string; type?: string; error?: string; register: UseFormRegister<FormInput> }) {
  const id = String(name);
  return <div className="form-field"><label htmlFor={id}>{label}</label><input id={id} aria-describedby={error ? `${id}-error` : undefined} aria-invalid={Boolean(error)} type={type ?? 'text'} {...register(name)} />{error && <p id={`${id}-error`} role="alert">{error}</p>}</div>;
}
