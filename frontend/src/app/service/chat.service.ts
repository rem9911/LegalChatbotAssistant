import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ChatRequest, ChatResponse } from '../models/chat.models';

@Injectable({
  providedIn: 'root'
})
export class ChatService {
  // L'URL de ton API Python (CORS est déjà configuré côté Python pour accepter tout)
  private apiUrl = 'http://localhost:8000/api/message';

  constructor(private http: HttpClient) { }

  sendMessage(query: string): Observable<ChatResponse> {
    const payload: ChatRequest = {
      query: query,
      mode: 'advanced' // On prépare le terrain pour le futur
    };
    return this.http.post<ChatResponse>(this.apiUrl, payload);
  }
}