export type ExamUpdateStatus = 'UPCOMING' | 'APPLICATION_OPEN' | 'APPLICATION_CLOSED' | 'DATES_AWAITED';

export interface GovernmentExamUpdate {
  id: string;
  title: string;
  authority: string;
  recruitment_level: 'CENTRAL' | 'STATE';
  state: string | null;
  notification_date: string | null;
  application_start_date: string | null;
  application_end_date: string | null;
  fee_payment_last_date: string | null;
  exam_date: string | null;
  qualification: string | null;
  source_url: string;
  notification_url: string | null;
  application_url: string | null;
  is_published: boolean;
  verified_at: string | null;
  status: ExamUpdateStatus;
}
