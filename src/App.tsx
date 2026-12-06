import { lazy, Suspense } from 'react';
import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import { Layout } from './app/Layout';
import { RequireAuth } from './app/RequireAuth';
import { RequireLibrarian } from './app/RequireLibrarian';
import { CatalogRoute } from './pages/CatalogRoute';
import { BookDetailsRoute } from './pages/BookDetailsRoute';
import { WishlistRoute } from './pages/WishlistRoute';
import { LoginRoute } from './pages/LoginRoute';
import { RegisterRoute } from './pages/RegisterRoute';
import { NotFoundRoute } from './pages/NotFoundRoute';

const BookForm = lazy(async () => import('./features/books/BookForm').then((module) => ({ default: module.BookForm })));
const router = createBrowserRouter([
  { path: '/', element: <Layout />, children: [
    { index: true, element: <Navigate replace to="/books" /> },
    { path: 'books', children: [
      { index: true, element: <CatalogRoute /> },
      { element: <RequireLibrarian />, children: [
        { path: 'new', element: <Suspense fallback={<p role="status">Загружаем форму…</p>}><BookForm /></Suspense> },
        { path: ':bookId/edit', element: <Suspense fallback={<p role="status">Загружаем форму…</p>}><BookForm /></Suspense> }
      ] },
      { path: ':bookId', element: <BookDetailsRoute /> }
    ] },
    { element: <RequireAuth />, children: [{ path: 'wishlist', element: <WishlistRoute /> }] },
    { path: 'login', element: <LoginRoute /> },
    { path: 'register', element: <RegisterRoute /> },
    { path: '*', element: <NotFoundRoute /> }
  ] }
]);
export default function App() { return <RouterProvider router={router} />; }
