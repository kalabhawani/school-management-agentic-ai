import { COURSE_ENDPOINTS } from '@/constants/config';
import { studentApi } from '@/services/api';
import { tokenService } from '@/services/token.service';
import type { CourseResponse } from '@/types/course';

async function getStudentToken(): Promise<string> {
  const token = await tokenService.getAccessToken();
  if (!token) {
    throw new Error('Your student session has expired. Please log in again.');
  }
  return token;
}

export const studentCourseService = {
  async getCourses(): Promise<CourseResponse[]> {
    const token = await getStudentToken();
    return studentApi<CourseResponse[]>(COURSE_ENDPOINTS.LIST, { token });
  },

  async getCourse(courseId: string): Promise<CourseResponse> {
    const token = await getStudentToken();
    return studentApi<CourseResponse>(
      COURSE_ENDPOINTS.DETAIL(courseId),
      { token },
    );
  },
};
