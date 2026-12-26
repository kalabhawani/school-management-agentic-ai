const API_URL = process.env.EXPO_PUBLIC_API_URL;

if (!API_URL) {
  throw new Error('EXPO_PUBLIC_API_URL is not configured');
}

export const API_CONFIG = {
  BASE_URL: API_URL.replace(/\/+$/, ''),
  TIMEOUT: 15000,
} as const;

export const AUTH_ENDPOINTS = {
  LOGIN: '/api/student/auth/login',
  REFRESH: '/api/student/auth/refresh',
  LOGOUT: '/api/student/auth/logout',
  ME: '/api/student/auth/me',
} as const;

export const COURSE_ENDPOINTS = {
  LIST: '/api/student/courses',
  DETAIL: (id: string) => `/api/student/courses/${id}`,
  MATERIALS: (id: string) => `/api/student/courses/${id}/materials`,
  MATERIAL: (id: string) => `/api/student/materials/${id}`,
  MATERIAL_CONTENT: (id: string) =>
    `/api/student/materials/${id}/content`,
} as const;
