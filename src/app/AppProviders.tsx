import { useCallback, useEffect, useMemo, useState, type PropsWithChildren } from 'react';
import { getCurrentUser, login as loginRequest, register as registerRequest, type RegistrationInput } from '../api/auth';
import { clearTokens, getStoredTokens, storeTokens } from '../api/client';
import { AuthContext, ThemeContext, type Theme } from './contexts';

export function AppProviders({ children }: PropsWithChildren) {
  const [theme, setTheme] = useState<Theme>('light');
  const [user, setUser] = useState<Awaited<ReturnType<typeof getCurrentUser>> | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    if (!getStoredTokens()) {
      setLoading(false);
      return () => controller.abort();
    }
    void getCurrentUser(controller.signal)
      .then((currentUser) => { if (!controller.signal.aborted) setUser(currentUser); })
      .catch(() => { if (!controller.signal.aborted) { clearTokens(); setUser(null); } })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    clearTokens();
    const tokens = await loginRequest(email, password);
    storeTokens(tokens);
    try {
      setUser(await getCurrentUser());
    } catch (error) {
      clearTokens();
      throw error;
    }
  }, []);

  const register = useCallback(async (input: RegistrationInput) => {
    await registerRequest(input);
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
  }, []);
  const themeValue = useMemo(() => ({ theme, toggleTheme: () => setTheme((current) => current === 'light' ? 'dark' : 'light') }), [theme]);
  const authValue = useMemo(() => ({ user, loading, login, register, logout }), [user, loading, login, register, logout]);
  return <ThemeContext.Provider value={themeValue}><AuthContext.Provider value={authValue}><div data-theme={theme}>{children}</div></AuthContext.Provider></ThemeContext.Provider>;
}
