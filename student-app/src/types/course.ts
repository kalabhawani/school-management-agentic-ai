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

export interface StudentCourseCatalogItem {
  id: string;
  exam_id: string;
  exam_title: string;
  name: string;
  description: string;
  schedule: string;
  duration: string;
  price: string;
  faculty_id: string;
  faculty_name: string | null;
}
