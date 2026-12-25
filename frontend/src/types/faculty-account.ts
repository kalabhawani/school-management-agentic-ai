
import type { User } from "@/types/auth";

export interface CreateFacultyAccountRequest {
  email: string;
  password: string;
}

export type CreateFacultyAccountResponse = User;
