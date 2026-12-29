export type CourseStatus = 'DRAFT' | 'PUBLISHED';

export interface CourseResponse {
  id: string;
  created_by: string;
  title: string;
  description: string;
  category: string;
  price: string;
  thumbnail_url: string | null;
  banner_url: string | null;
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

export interface StudentCourseDetail extends StudentCourseCatalogItem {
  exam_thumbnail_url: string | null;
  exam_banner_url: string | null;
  created_at: string;
}

export interface StudentDemoMaterial {
  id: string;
  title: string;
  description: string | null;
  original_filename: string;
  content_type: string;
  file_size: number;
  content_url: string;
}

export interface StudentCoursePurchase {
  id: string;
  batch_id: string;
  amount_paid: string;
  currency: string;
  status: 'PENDING' | 'CONFIRMED' | 'FAILED' | 'REFUNDED';
  confirmed_at: string | null;
}
