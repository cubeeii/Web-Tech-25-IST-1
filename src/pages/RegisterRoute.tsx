import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { ApiError } from '../api/client';
import { useAuth } from '../app/contextHooks';

const registerSchema = z.object({
  full_name: z.string().trim().min(2, 'Введите имя (не менее 2 символов).').max(160),
  email: z.string().trim().email('Введите корректный e-mail.'),
  password: z.string().min(8, 'Не менее 8 символов.').max(72, 'Не более 72 символов.')
    .regex(/[A-Za-zА-Яа-яЁё]/, 'Добавьте букву.').regex(/[0-9]/, 'Добавьте цифру.'),
  password_confirmation: z.string()
}).refine((values) => values.password === values.password_confirmation, {
  path: ['password_confirmation'],
  message: 'Пароли не совпадают.'
});
type RegisterValues = z.infer<typeof registerSchema>;

export function RegisterRoute() {
  const { register: registerAccount, user } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState('');
  const form = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const submit = form.handleSubmit(async (values) => {
    setServerError('');
    try {
      await registerAccount({
        email: values.email,
        full_name: values.full_name,
        password: values.password
      });
      navigate('/login?registered=1', { replace: true });
    } catch (error) {
      setServerError(error instanceof ApiError ? error.message : 'Не удалось создать аккаунт.');
    }
  });

  if (user) return <section className="form-page"><h1>Аккаунт уже активен</h1><p>{user.full_name} · {user.role}</p><Link to="/books">Перейти в каталог</Link></section>;
  return (
    <section className="form-page">
      <h1>Регистрация в BookNest</h1>
      <p>Новый аккаунт получает роль читателя.</p>
      <form onSubmit={submit} noValidate>
        <div className="form-field">
          <label htmlFor="register-name">Имя</label>
          <input id="register-name" autoComplete="name" {...form.register('full_name')} aria-invalid={Boolean(form.formState.errors.full_name)} aria-describedby={form.formState.errors.full_name ? 'register-name-error' : undefined} />
          {form.formState.errors.full_name && <p id="register-name-error" role="alert">{form.formState.errors.full_name.message}</p>}
        </div>
        <div className="form-field">
          <label htmlFor="register-email">E-mail</label>
          <input id="register-email" autoComplete="email" type="email" {...form.register('email')} aria-invalid={Boolean(form.formState.errors.email)} aria-describedby={form.formState.errors.email ? 'register-email-error' : undefined} />
          {form.formState.errors.email && <p id="register-email-error" role="alert">{form.formState.errors.email.message}</p>}
        </div>
        <div className="form-field">
          <label htmlFor="register-password">Пароль</label>
          <input id="register-password" autoComplete="new-password" type="password" {...form.register('password')} aria-invalid={Boolean(form.formState.errors.password)} aria-describedby={form.formState.errors.password ? 'register-password-error' : undefined} />
          <span className="form-hint">Не менее 8 символов, буквы и цифры.</span>
          {form.formState.errors.password && <p id="register-password-error" role="alert">{form.formState.errors.password.message}</p>}
        </div>
        <div className="form-field">
          <label htmlFor="register-password-confirmation">Повторите пароль</label>
          <input id="register-password-confirmation" autoComplete="new-password" type="password" {...form.register('password_confirmation')} aria-invalid={Boolean(form.formState.errors.password_confirmation)} aria-describedby={form.formState.errors.password_confirmation ? 'register-password-confirmation-error' : undefined} />
          {form.formState.errors.password_confirmation && <p id="register-password-confirmation-error" role="alert">{form.formState.errors.password_confirmation.message}</p>}
        </div>
        {serverError && <p role="alert">{serverError}</p>}
        <button className="btn" disabled={form.formState.isSubmitting} type="submit">{form.formState.isSubmitting ? 'Создаём аккаунт…' : 'Зарегистрироваться'}</button>
      </form>
      <p>Уже зарегистрированы? <Link to="/login">Войти</Link></p>
    </section>
  );
}
