
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react';

import { studentAuthService } from '@/services/auth.service';
import { tokenService } from '@/services/token.service';
import { catalogCacheService } from '@/services/catalog-cache.service';
import type {
  StudentLoginRequest,
  StudentResponse,
} from '@/types/auth';

interface AuthContextType {
  student: StudentResponse | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (credentials: StudentLoginRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(
  undefined,
);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [student, setStudent] = useState<StudentResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const restoreSession = useCallback(async () => {
    try {
      let token = await tokenService.getAccessToken();

      // Web uses the HttpOnly refresh cookie to restore its session.
      if (!token) {
        const refreshed = await studentAuthService.refresh();
        token = refreshed.access_token;
        await tokenService.setAccessToken(token);
      }

      const profile = await studentAuthService.getMe(token);
      setStudent(profile);
    } catch {
      await tokenService.removeAccessToken();
      // Keep the last signed-in student's cache for offline recovery.
      // A different account's cache is cleared when that account logs in.
      setStudent(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void restoreSession();
  }, [restoreSession]);

  const login = async (credentials: StudentLoginRequest) => {
    const response = await studentAuthService.login(credentials);

    // Course and material caches are account-specific. Never reuse another
    // student's cached access list after a new login.
    await catalogCacheService.clearAll();
    await tokenService.setAccessToken(response.access_token);
    setStudent(response.student);
  };

  const logout = async () => {
    const token = await tokenService.getAccessToken();

    try {
      await studentAuthService.logout(token ?? undefined);
    } finally {
      await tokenService.removeAccessToken();
      await catalogCacheService.clearAll().catch(() => undefined);
      setStudent(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        student,
        isLoading,
        isAuthenticated: student !== null,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }

  return context;
}
