export interface ChatRequest {
  query: string;
  mode: string;
}

export interface Source {
  article_number: string;
  content: string;
  score: number;
  metadata: any;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
  processing_time: number;
}

export interface ChatMessage {
  content: string;
  sender: 'user' | 'bot';
  sources?: Source[];
  timestamp: Date;
}