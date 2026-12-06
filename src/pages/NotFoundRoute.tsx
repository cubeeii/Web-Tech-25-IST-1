import { Link } from 'react-router-dom';

export function NotFoundRoute() {
  return <section className="empty-state"><h1>Страница не найдена</h1><p>Такого адреса нет в BookNest.</p><Link to="/books">Вернуться в каталог</Link></section>;
}
