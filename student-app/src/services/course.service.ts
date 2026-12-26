import { COURSE_ENDPOINTS } from '@/constants/config';
import { studentApi } from '@/services/api';
import { tokenService } from '@/services/token.service';
import type {
  CourseResponse,
  StudentCourseCatalogItem,
  StudentCourseDetail,
  StudentCoursePurchase,
  StudentDemoMaterial,
} from '@/types/course';

async function getStudentToken(): Promise<string> {
  const token = await tokenService.getAccessToken();
  if (!token) throw new Error('Your student session has expired. Please log in again.');
  return token;
}

export const studentCourseService = {
  async getCourses(): Promise<CourseResponse[]> {
    return studentApi<CourseResponse[]>(COURSE_ENDPOINTS.LIST, { token: await getStudentToken() });
  },
  async getCourse(courseId: string): Promise<CourseResponse> {
    return studentApi<CourseResponse>(COURSE_ENDPOINTS.DETAIL(courseId), { token: await getStudentToken() });
  },
  async getExamCourses(examId: string): Promise<StudentCourseCatalogItem[]> {
    return studentApi<StudentCourseCatalogItem[]>(COURSE_ENDPOINTS.CATALOG(examId), { token: await getStudentToken() });
  },
  async getMyCourses(): Promise<StudentCourseCatalogItem[]> {
    return studentApi<StudentCourseCatalogItem[]>(COURSE_ENDPOINTS.MY_COURSES, { token: await getStudentToken() });
  },
  async getCourseDetail(courseId: string): Promise<StudentCourseDetail> {
    return studentApi<StudentCourseDetail>(COURSE_ENDPOINTS.CATALOG_DETAIL(courseId), { token: await getStudentToken() });
  },
  async purchaseCourse(courseId: string): Promise<StudentCoursePurchase> {
    return studentApi<StudentCoursePurchase>(COURSE_ENDPOINTS.PURCHASE(courseId), {
      method: 'POST',
      token: await getStudentToken(),
    });
  },
  async getDemoMaterials(courseId: string): Promise<StudentDemoMaterial[]> {
    return studentApi<StudentDemoMaterial[]>(COURSE_ENDPOINTS.MATERIALS(courseId), { token: await getStudentToken() });
  },
  async getMaterialContent(courseId: string, materialId: string): Promise<{ url: string; token: string }> {
    return {
      url: `${COURSE_ENDPOINTS.MATERIAL_CONTENT(courseId, materialId)}`,
      token: await getStudentToken(),
    };
  },
};
