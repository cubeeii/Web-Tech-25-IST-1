import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { z } from 'zod';
import { ApiError } from '../api/client';
import { useAuth } from '../app/contextHooks';

const loginSchema = z.object({
  email: z.string().email('Введите корректный e-mail.'),
  password: z.string().min(8, 'Пароль должен содержать не менее 8 символов.')
});
type LoginValues = z.infer<typeof loginSchema>;

export function LoginRoute() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const [serverError, setServerError] = useState('');
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname;
  const destination = from?.startsWith('/') ? from : '/wishlist';
  const form = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  const submit = form.handleSubmit(async (values) => {
    setServerError('');
    try {
      await login(values.email, values.password);
      navigate(destination, { replace: true });
    } catch (error) {
      setServerError(error instanceof ApiError ? error.message : 'Не удалось войти. Повторите попытку.');
    }
  });

  if (user) return <section className="form-page"><h1>Вы уже вошли</h1><p role="status">{user.full_name} · {user.role}</p><Link to="/books">Перейти в каталог</Link></section>;
  return (
    <section className="form-page">
      <h1>Вход в BookNest</h1>
      <p>Введите e-mail и пароль, указанные при регистрации.</p>
      {searchParams.get('registered') === '1' && <p role="status">Аккаунт создан. Теперь войдите.</p>}
      <form onSubmit={submit} noValidate>
        <div className="form-field">
          <label htmlFor="login-email">E-mail</label>
          <input id="login-email" autoComplete="email" type="email" {...form.register('email')} aria-invalid={Boolean(form.formState.errors.email)} aria-describedby={form.formState.errors.email ? 'login-email-error' : undefined} />
          {form.formState.errors.email && <p id="login-email-error" role="alert">{form.formState.errors.email.message}</p>}
        </div>
        <div className="form-field">
          <label htmlFor="login-password">Пароль</label>
          <input id="login-password" autoComplete="current-password" type="password" {...form.register('password')} aria-invalid={Boolean(form.formState.errors.password)} aria-describedby={form.formState.errors.password ? 'login-password-error' : undefined} />
          {form.formState.errors.password && <p id="login-password-error" role="alert">{form.formState.errors.password.message}</p>}
        </div>
        {serverError && <p role="alert">{serverError}</p>}
        <button className="btn" disabled={form.formState.isSubmitting} type="submit">{form.formState.isSubmitting ? 'Входим…' : 'Войти'}</button>
      </form>
      <p>Нет аккаунта? <Link to="/register">Зарегистрироваться</Link></p>
    </section>
  );
}
