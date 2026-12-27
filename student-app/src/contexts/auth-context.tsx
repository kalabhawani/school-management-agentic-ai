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
import { offlineSessionService } from '@/services/offline-session.service';
import { isConnectivityError } from '@/services/api';
import type { StudentLoginRequest, StudentResponse } from '@/types/auth';

interface AuthContextType {
  student: StudentResponse | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  isOffline: boolean;
  login: (credentials: StudentLoginRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [student, setStudent] = useState<StudentResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const restoreSession = useCallback(async () => {
    try {
      let token = await tokenService.getAccessToken();
      if (!token) {
        const refreshed = await studentAuthService.refresh();
        token = refreshed.access_token;
        await tokenService.setAccessToken(token);
      }
      const profile = await studentAuthService.getMe(token);
      await catalogCacheService.setAccountId(profile.id);
      await offlineSessionService.save(profile);
      setStudent(profile);
      setIsOffline(false);
    } catch (error) {
      if (isConnectivityError(error)) {
        const cachedStudent = await offlineSessionService.restore();
        if (cachedStudent) {
          await catalogCacheService.setAccountId(cachedStudent.id);
          setStudent(cachedStudent);
          setIsOffline(true);
        } else {
          setStudent(null);
          setIsOffline(false);
        }
      } else {
        // An explicit server denial (401/403, inactive account, etc.) must
        // never be bypassed by an offline session.
        await tokenService.removeAccessToken();
        await offlineSessionService.clear();
        setStudent(null);
        setIsOffline(false);
      }
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void restoreSession();
  }, [restoreSession]);

  const login = async (credentials: StudentLoginRequest) => {
    const response = await studentAuthService.login(credentials);
    await catalogCacheService.setAccountId(response.student.id);
    await tokenService.setAccessToken(response.access_token);
    await offlineSessionService.save(response.student);
    setStudent(response.student);
    setIsOffline(false);
  };

  const logout = async () => {
    const token = await tokenService.getAccessToken();
    try {
      await studentAuthService.logout(token ?? undefined);
    } finally {
      await tokenService.removeAccessToken();
      await offlineSessionService.clear();
      setStudent(null);
      setIsOffline(false);
    }
  };

  return (
    <AuthContext.Provider value={{
      student,
      isLoading,
      isAuthenticated: student !== null,
      isOffline,
      login,
      logout,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}
