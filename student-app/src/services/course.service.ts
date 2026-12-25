
import { COURSE_ENDPOINTS } from '@/constants/config';
import { studentApi } from '@/services/api';
import type { CourseResponse } from '@/types/course';

export const studentCourseService = {
  async getCourses(): Promise<CourseResponse[]> {
    return studentApi<CourseResponse[]>(COURSE_ENDPOINTS.LIST);
  },

  async getCourse(courseId: string): Promise<CourseResponse> {
    return studentApi<CourseResponse>(
      COURSE_ENDPOINTS.DETAIL(courseId),
    );
  },
};
