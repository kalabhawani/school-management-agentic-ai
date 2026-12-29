
export type CourseStatus = "DRAFT" | "PUBLISHED";

export interface Course {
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

export interface CourseCreate {
  title: string;
  description: string;
  category: string;
  price: string;
  thumbnail_url: string | null;
  banner_url: string | null;
}

export type CourseUpdate = Partial<CourseCreate>;
