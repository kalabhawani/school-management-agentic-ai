const API_URL = process.env.EXPO_PUBLIC_API_URL;

if (!API_URL) throw new Error('EXPO_PUBLIC_API_URL is not configured');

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

export const EXAM_UPDATE_ENDPOINTS = {
  LIST: (state: string) => `/api/student/exam-updates?state=${encodeURIComponent(state)}`,
} as const;

export const COURSE_ENDPOINTS = {
  LIST: '/api/student/courses',
  DETAIL: (id: string) => `/api/student/courses/${id}`,
  CATALOG_VERSION: '/api/student/courses/catalog/version',
  CATALOG: (examId: string) => `/api/student/courses/catalog?exam_id=${encodeURIComponent(examId)}`,
  MY_COURSES: '/api/student/courses/my-courses',
  CATALOG_DETAIL: (id: string) => `/api/student/courses/catalog/${id}/detail`,
  PURCHASE: (id: string) => `/api/student/courses/catalog/${id}/purchase`,
  MATERIALS: (id: string) => `/api/student/courses/catalog/${id}/materials`,
  MATERIAL_CONTENT: (courseId: string, materialId: string) =>
    `/api/student/courses/catalog/${courseId}/materials/${materialId}/content`,
} as const;
