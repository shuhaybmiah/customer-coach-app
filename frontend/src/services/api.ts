// Use a mock API for GitHub Pages or a real backend if deployed elsewhere
const API_BASE_URL = process.env.REACT_APP_API_BASE_URL ||
  (window.location.hostname === 'shuhaybmiah.github.io' ?
   'https://mock-api-url-or-serverless-function.com/api/v1' :
   'http://localhost:8000/api/v1');

export interface ChatMessage {
  message: string;
  session_id?: string;
  conversation_history?: any[];
}

export interface ChatResponse {
  message: string;
  session_id: string;
  metadata?: {
    rag_performed?: boolean;
    documents_retrieved?: number;
    source_files?: string[];
    llm_model?: string;
    processing_successful?: boolean;
  };
}

export const chatService = {
  async sendMessage(message: string, sessionId?: string): Promise<ChatResponse> {
    try {
      console.log('🚀 Sending message to RAG API:', message);

      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: message,
          session_id: sessionId || `session_${Date.now()}`,
        }),
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error('RAG API error response:', errorText);
        throw new Error(`HTTP error! status: ${response.status} - ${errorText}`);
      }

      const data: ChatResponse = await response.json();
      console.log('✅ RAG API response received:', {
        ragPerformed: data.metadata?.rag_performed,
        documentsRetrieved: data.metadata?.documents_retrieved,
        responseLength: data.message.length
      });

      return data;
    } catch (error) {
      console.error('❌ Error calling RAG API:', error);
      throw new Error(`Failed to get response from RAG system: ${error}`);
    }
  },

  async getHealth(): Promise<any> {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      return await response.json();
    } catch (error) {
      console.error('Health check failed:', error);
      throw error;
    }
  },

  async getRAGStatus(): Promise<any> {
    try {
      const response = await fetch(`${API_BASE_URL}/rag-status`);
      return await response.json();
    } catch (error) {
      console.error('RAG status check failed:', error);
      throw error;
    }
  }
};

// Also export as chatAPI for backward compatibility
export const chatAPI = chatService;
