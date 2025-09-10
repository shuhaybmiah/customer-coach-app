export interface ChatMessage {
  id?: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string; // Changed from Date to string to match ISO string format
  metadata?: {
    rag_performed?: boolean;
    documents_retrieved?: number;
    source_files?: string[];
    llm_model?: string;
    processing_successful?: boolean;
  };
}

export interface ChatResponse {
  message: string;
  session_id: string;
  sources?: string[]; // Added sources property that ChatInterface expects
  metadata?: {
    rag_performed?: boolean;
    documents_retrieved?: number;
    source_files?: string[];
    llm_model?: string;
    processing_successful?: boolean;
  };
}

export interface APIResponse {
  success: boolean;
  data?: any;
  error?: string;
}

export interface RAGMetadata {
  rag_performed: boolean;
  documents_retrieved: number;
  source_files: string[];
  llm_model: string;
  processing_successful: boolean;
}
