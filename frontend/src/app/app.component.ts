import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService } from './service/chat.service';
import { ChatMessage } from './models/chat.models';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule], // On a besoin de FormsModule pour [(ngModel)]
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']
})
export class AppComponent {
  messages: ChatMessage[] = [
    { 
      content: "Bonjour Maître ! Je suis votre assistant juridique. Quelle est votre question sur le Code de la Consommation ?", 
      sender: 'bot', 
      timestamp: new Date() 
    }
  ];
  userInput: string = '';
  isLoading: boolean = false;
  currentMode: 'naive' | 'advanced' | 'compare' = 'advanced';

  constructor(private chatService: ChatService) {}

  sendMessage() {
    if (!this.userInput.trim()) return;

    // 1. Ajouter le message utilisateur
    const query = this.userInput;
    this.messages.push({ content: query, sender: 'user', timestamp: new Date() });
    this.userInput = '';
    this.isLoading = true;

    // 2. Appel API
    this.chatService.sendMessage(query, this.currentMode).subscribe({
      next: (resp) => {
        
        // Cas 1 : Réponse Comparaison
        if (resp.comparison) {
            this.messages.push({
                sender: 'bot',
                timestamp: new Date(),
                comparisonData: resp.comparison // On stocke les deux résultats
            });
        } 
        // Cas 2 : Réponse Standard
        else {
            this.messages.push({
                content: resp.answer,
                sender: 'bot',
                sources: resp.sources,
                timestamp: new Date()
            });
        }
        this.isLoading = false;
      },
      error: (err) => {
        console.error(err);
        this.messages.push({ content: "Erreur serveur.", sender: 'bot', timestamp: new Date() });
        this.isLoading = false;
      }
    });
  }
}