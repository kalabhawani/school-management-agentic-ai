
export interface StudentLoginRequest {
  email: string;
  password: string;
}

export interface StudentResponse {
  id: string;
  full_name: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface StudentLoginResponse {
  access_token: string;
  token_type: string;
  student: StudentResponse;
}

export interface StudentRefreshResponse {
  access_token: string;
  token_type: string;
}
