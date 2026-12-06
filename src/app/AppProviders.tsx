import { useMemo, useState, type PropsWithChildren } from 'react';
import { AuthContext, ThemeContext, type Theme } from './contexts';

export function AppProviders({ children }: PropsWithChildren) {
  const [theme, setTheme] = useState<Theme>('light');
  const [user, setUser] = useState<{ name: string } | null>(null);
  const themeValue = useMemo(() => ({ theme, toggleTheme: () => setTheme((current) => current === 'light' ? 'dark' : 'light') }), [theme]);
  const authValue = useMemo(() => ({ user, loginDemo: () => setUser({ name: 'Читатель BookNest' }) }), [user]);
  return <ThemeContext.Provider value={themeValue}><AuthContext.Provider value={authValue}><div data-theme={theme}>{children}</div></AuthContext.Provider></ThemeContext.Provider>;
}
