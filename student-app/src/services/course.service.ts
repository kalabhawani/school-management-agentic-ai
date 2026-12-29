import { COURSE_ENDPOINTS } from '@/constants/config';
import { studentApi, isConnectivityError, StudentApiError } from '@/services/api';
import { catalogCacheService } from '@/services/catalog-cache.service';
import { tokenService } from '@/services/token.service';
import type {
  CourseResponse,
  StudentCourseCatalogItem,
  StudentCourseDetail,
  StudentCoursePurchase,
  StudentDemoMaterial,
} from '@/types/course';

interface CatalogVersionResponse {
  catalog_version: string;
}

async function getStudentToken(): Promise<string> {
  const token = await tokenService.getAccessToken();
  if (!token) throw new StudentApiError(503, 'The server is unreachable and no online token is available.');
  return token;
}

async function getCatalogVersion(): Promise<string> {
  const response = await studentApi<CatalogVersionResponse>(COURSE_ENDPOINTS.CATALOG_VERSION, {
    token: await getStudentToken(),
  });
  return response.catalog_version;
}

function canUseCachedFallback(error: unknown): boolean {
  return isConnectivityError(error) || (error instanceof StudentApiError && error.status >= 500);
}

async function syncCatalog<T>(
  key: string,
  fetchLatest: () => Promise<T>,
  force = false,
): Promise<T> {
  const cached = await catalogCacheService.read<T>(key);
  try {
    let version: string;
    try {
      version = await getCatalogVersion();
    } catch (error) {
      // The version endpoint is intentionally never cached. If it is unreachable,
      // let the endpoint-level response cache serve the previously visited screen.
      if (canUseCachedFallback(error) && cached) return cached.data;
      if (canUseCachedFallback(error)) return await fetchLatest();
      throw error;
    }
    if (!force && cached?.version === version) return cached.data;

    const data = await fetchLatest();
    await catalogCacheService.write(key, { version, data, savedAt: Date.now() });
    return data;
  } catch (error) {
    if (canUseCachedFallback(error) && cached) return cached.data;
    throw error;
  }
}

export const studentCourseService = {
  async getCachedExams(): Promise<CourseResponse[] | null> {
    return (await catalogCacheService.read<CourseResponse[]>('exams'))?.data ?? null;
  },
  async syncExams(force = false): Promise<CourseResponse[]> {
    return syncCatalog('exams', async () => studentApi<CourseResponse[]>(COURSE_ENDPOINTS.LIST, {
      token: await getStudentToken(),
    }), force);
  },
  async getCachedExamCourses(examId: string): Promise<StudentCourseCatalogItem[] | null> {
    return (await catalogCacheService.read<StudentCourseCatalogItem[]>(`courses-${examId}`))?.data ?? null;
  },
  async syncExamCourses(examId: string, force = false): Promise<StudentCourseCatalogItem[]> {
    return syncCatalog(`courses-${examId}`, async () => studentApi<StudentCourseCatalogItem[]>(
      COURSE_ENDPOINTS.CATALOG(examId), { token: await getStudentToken() },
    ), force);
  },
  async getCourses(): Promise<CourseResponse[]> {
    return studentApi<CourseResponse[]>(COURSE_ENDPOINTS.LIST, { token: await getStudentToken() });
  },
  async getCourse(courseId: string): Promise<CourseResponse> {
    return studentApi<CourseResponse>(COURSE_ENDPOINTS.DETAIL(courseId), { token: await getStudentToken() });
  },
  async getExamCourses(examId: string): Promise<StudentCourseCatalogItem[]> {
    return studentApi<StudentCourseCatalogItem[]>(COURSE_ENDPOINTS.CATALOG(examId), { token: await getStudentToken() });
  },
  async getCachedMyCourses(): Promise<StudentCourseCatalogItem[] | null> {
    return (await catalogCacheService.read<StudentCourseCatalogItem[]>('my-courses'))?.data ?? null;
  },
  async syncMyCourses(): Promise<StudentCourseCatalogItem[]> {
    try {
      const courses = await studentApi<StudentCourseCatalogItem[]>(COURSE_ENDPOINTS.MY_COURSES, {
        token: await getStudentToken(),
      });
      await catalogCacheService.write('my-courses', {
        version: 'student-access',
        data: courses,
        savedAt: Date.now(),
      });
      return courses;
    } catch (error) {
      const cached = await this.getCachedMyCourses();
      if (canUseCachedFallback(error) && cached) return cached;
      throw error;
    }
  },
  async getMyCourses(): Promise<StudentCourseCatalogItem[]> {
    return this.syncMyCourses();
  },
  async getCachedDemoMaterials(courseId: string): Promise<StudentDemoMaterial[] | null> {
    return (await catalogCacheService.read<StudentDemoMaterial[]>(`materials-${courseId}`))?.data ?? null;
  },
  async syncDemoMaterials(courseId: string): Promise<StudentDemoMaterial[]> {
    try {
      const materials = await studentApi<StudentDemoMaterial[]>(COURSE_ENDPOINTS.MATERIALS(courseId), {
        token: await getStudentToken(),
      });
      await catalogCacheService.write(`materials-${courseId}`, {
        version: 'student-access',
        data: materials,
        savedAt: Date.now(),
      });
      return materials;
    } catch (error) {
      const cached = await this.getCachedDemoMaterials(courseId);
      if (canUseCachedFallback(error) && cached) return cached;
      throw error;
    }
  },
  async getCachedCourseDetail(courseId: string): Promise<StudentCourseDetail | null> {
    return (await catalogCacheService.read<StudentCourseDetail>(`course-detail-${courseId}`))?.data ?? null;
  },
  async syncCourseDetail(courseId: string, force = false): Promise<StudentCourseDetail> {
    return syncCatalog(`course-detail-${courseId}`, async () => studentApi<StudentCourseDetail>(
      COURSE_ENDPOINTS.CATALOG_DETAIL(courseId), { token: await getStudentToken() },
    ), force);
  },
  async getCourseDetail(courseId: string): Promise<StudentCourseDetail> {
    return this.syncCourseDetail(courseId);
  },
  // Bypass cached fallback: checkout is enabled only after a fresh server response.
  async getCourseDetailOnline(courseId: string): Promise<StudentCourseDetail> {
    const detail = await studentApi<StudentCourseDetail>(
      COURSE_ENDPOINTS.CATALOG_DETAIL(courseId), { token: await getStudentToken() },
    );
    await catalogCacheService.write(`course-detail-${courseId}`, {
      version: 'student-access',
      data: detail,
      savedAt: Date.now(),
    });
    return detail;
  },
  async purchaseCourse(courseId: string): Promise<StudentCoursePurchase> {
    return studentApi<StudentCoursePurchase>(COURSE_ENDPOINTS.PURCHASE(courseId), {
      method: 'POST', token: await getStudentToken(),
    });
  },
  async getDemoMaterials(courseId: string): Promise<StudentDemoMaterial[]> {
    return this.syncDemoMaterials(courseId);
  },
  async getMaterialContent(courseId: string, materialId: string): Promise<{ url: string; token: string }> {
    return {
      url: `${COURSE_ENDPOINTS.MATERIAL_CONTENT(courseId, materialId)}`,
      token: await getStudentToken(),
    };
  },
};
