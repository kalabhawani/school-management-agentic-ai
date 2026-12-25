
import { AUTH_ENDPOINTS } from '@/constants/config';
import { studentApi } from '@/services/api';
import type {
  StudentLoginRequest,
  StudentLoginResponse,
  StudentRefreshResponse,
  StudentResponse,
} from '@/types/auth';

export const studentAuthService = {
  async login(
    credentials: StudentLoginRequest,
  ): Promise<StudentLoginResponse> {
    return studentApi<StudentLoginResponse>(AUTH_ENDPOINTS.LOGIN, {
      method: 'POST',
      body: credentials,
    });
  },

  async refresh(): Promise<StudentRefreshResponse> {
    return studentApi<StudentRefreshResponse>(AUTH_ENDPOINTS.REFRESH, {
      method: 'POST',
    });
  },

  async logout(token?: string): Promise<void> {
    return studentApi<void>(AUTH_ENDPOINTS.LOGOUT, {
      method: 'POST',
      token,
    });
  },

  async getMe(token: string): Promise<StudentResponse> {
    return studentApi<StudentResponse>(AUTH_ENDPOINTS.ME, {
      method: 'GET',
      token,
    });
  },
};
