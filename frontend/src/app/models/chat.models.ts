export interface ChatRequest {
  query: string;
  mode: string;
}

// export interface Source {
//   article_number: string;
//   content: string;
//   score: number;
//   metadata: any;
// }

// export interface ChatResponse {
//   answer: string;
//   sources: Source[];
//   processing_time: number;
// }

// export interface ChatMessage {
//   content: string;
//   sender: 'user' | 'bot';
//   sources?: Source[];
//   timestamp: Date;
// }
export interface Source {
    article_number: string;
    content: string;
    score: number;
    metadata?: any;
}

export interface ChatResult {
    answer: string;
    sources: Source[];
    processing_time: number;
}

export interface ChatResponse {
    answer?: string;
    sources?: Source[];
    processing_time?: number;
    // Nouveau champ optionnel
    comparison?: {
        naive: ChatResult;
        advanced: ChatResult;
    };
}

export interface ChatMessage {
    content?: string; // Optionnel car en mode compare, le contenu est dans 'comparison'
    sender: 'user' | 'bot';
    timestamp: Date;
    sources?: Source[];
    isStreaming?: boolean; // For streaming animation
    // Pour gérer l'affichage split
    comparisonData?: {
        naive: ChatResult;
        advanced: ChatResult;
    };
}