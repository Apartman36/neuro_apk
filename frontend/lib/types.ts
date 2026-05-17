export type Source = {
  title: string;
  url: string;
  score?: number | null;
};

export type ChatResponse = {
  session_id: string;
  answer: string;
  sources: Source[];
  needs_contact: boolean;
  suggested_status: string;
};

export type FinalizeResponse = {
  request_id: string;
  category: string;
  status: string;
  summary: string;
  client_name?: string | null;
  client_email?: string | null;
  client_phone?: string | null;
  confidence?: number | null;
};

export type SupportRequest = {
  id: string;
  session_id?: string | null;
  created_at: string;
  updated_at: string;
  category: string;
  status: string;
  client_name?: string | null;
  client_email?: string | null;
  client_phone?: string | null;
  summary: string;
  confidence?: number | null;
  operator_comment?: string | null;
};

export type SupportRequestDetail = SupportRequest & {
  messages: Array<{
    id: string;
    role: string;
    content: string;
    created_at: string;
  }>;
  sources: Source[];
};

export type KnowledgeDocument = {
  id: string;
  url: string;
  title: string;
  section?: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
  indexed_at?: string | null;
};

export type CrawlStats = {
  pages_crawled: number;
  chunks_created: number;
  indexed_count: number;
  errors: string[];
  used_seed_data?: boolean;
};

