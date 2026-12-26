import { COURSE_ENDPOINTS } from '@/constants/config';
import { studentApi } from '@/services/api';
import type {
  CourseResponse,
  StudentCourseMaterial,
} from '@/types/course';

export const studentCourseService = {
  async getCourses(): Promise<CourseResponse[]> {
    return studentApi<CourseResponse[]>(COURSE_ENDPOINTS.LIST);
  },

  async getCourse(courseId: string): Promise<CourseResponse> {
    return studentApi<CourseResponse>(
      COURSE_ENDPOINTS.DETAIL(courseId),
    );
  },

  async getCourseMaterials(
    courseId: string,
  ): Promise<StudentCourseMaterial[]> {
    return studentApi<StudentCourseMaterial[]>(
      COURSE_ENDPOINTS.MATERIALS(courseId),
    );
  },

  async getMaterial(
    materialId: string,
  ): Promise<StudentCourseMaterial> {
    return studentApi<StudentCourseMaterial>(
      COURSE_ENDPOINTS.MATERIAL(materialId),
    );
  },
};
