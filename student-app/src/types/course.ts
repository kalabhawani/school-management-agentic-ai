export type CourseStatus = 'DRAFT' | 'PUBLISHED';

export interface CourseResponse {
  id: string;
  created_by: string;
  title: string;
  description: string;
  category: string;
  price: string;
  thumbnail_url: string | null;
  status: CourseStatus;
  created_at: string;
  updated_at: string;
}

export interface StudentCourseMaterial {
  id: string;
  course_id: string;
  batch_id: string;
  batch_name: string;
  title: string;
  description: string | null;
  content_type: 'application/pdf' | 'video/mp4';
  file_size: number;
  created_at: string;
  content_url: string;
}
