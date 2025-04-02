import { WebSocketMessage, Step } from '../types/websocket';

type MessageHandler = (message: WebSocketMessage) => void;

class WebSocketService {
  private ws: WebSocket | null = null;
  private messageHandlers: Set<MessageHandler> = new Set();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectTimeout: number = 1000; // Start with 1 second
  private steps: Step[] = [];
  private clientId: string | null = null;

  constructor() {
    this.connect();
  }

  private connect() {
    try {
      // Use the relative path that will be proxied by Vite
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      
      // Generate a client ID if we don't have one
      if (!this.clientId) {
        this.clientId = 'client-' + Date.now() + '-' + Math.random().toString(36).substring(2, 15);
        console.log(`Generated new client ID: ${this.clientId}`);
      }
      
      // Include client ID in the URL
      const wsUrl = `${protocol}//${window.location.host}/ws/${this.clientId}`;
      
      console.log(`Connecting to WebSocket at ${wsUrl}`);
      this.ws = new WebSocket(wsUrl);
      
      this.ws.onopen = () => {
        console.log('WebSocket connected successfully');
        this.reconnectAttempts = 0;
        this.reconnectTimeout = 1000;
        
        // Notify all handlers of connection status
        const connectionMessage: WebSocketMessage = {
          type: 'connection_status',
          data: { status: 'connected' }
        };
        this.messageHandlers.forEach(handler => handler(connectionMessage));
      };

      this.ws.onmessage = (event) => {
        try {
          // Check if the response looks like HTML
          if (typeof event.data === 'string' && 
              (event.data.trim().startsWith('<!DOCTYPE') || 
               event.data.trim().startsWith('<html'))) {
            console.error('Received HTML instead of JSON from WebSocket', event.data.substring(0, 200));
            
            const errorMessage: WebSocketMessage = {
              type: 'error',
              data: { 
                message: 'Server returned HTML instead of a proper WebSocket response. Check your server configuration.' 
              }
            };
            this.messageHandlers.forEach(handler => handler(errorMessage));
            return;
          }
          
          const message: WebSocketMessage = JSON.parse(event.data);
          
          // If it's a step update, add it to our steps array
          if (message.type === 'step_update') {
            const existingStepIndex = this.steps.findIndex(
              s => s.description === message.data.description
            );
            
            if (existingStepIndex >= 0) {
              // Update existing step
              this.steps[existingStepIndex] = message.data;
            } else {
              // Add new step
              this.steps.push(message.data);
            }
          }
          
          this.messageHandlers.forEach(handler => handler(message));
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
          console.error('Raw message:', typeof event.data === 'string' ? event.data.substring(0, 500) : 'Binary data');
          
          const errorMessage: WebSocketMessage = {
            type: 'error',
            data: { 
              message: 'Failed to parse WebSocket message. The server might be returning invalid data.' 
            }
          };
          this.messageHandlers.forEach(handler => handler(errorMessage));
        }
      };

      this.ws.onclose = (event) => {
        console.log(`WebSocket disconnected with code ${event.code}, reason: ${event.reason}`);
        
        // Notify all handlers of disconnection
        const disconnectMessage: WebSocketMessage = {
          type: 'connection_status',
          data: { 
            status: 'disconnected',
            code: event.code,
            reason: event.reason
          }
        };
        this.messageHandlers.forEach(handler => handler(disconnectMessage));
        
        this.attemptReconnect();
      };

      this.ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        
        // Notify all handlers of the error
        const errorMessage: WebSocketMessage = {
          type: 'error',
          data: { 
            message: 'WebSocket connection error. Check if the server is running properly.' 
          }
        };
        this.messageHandlers.forEach(handler => handler(errorMessage));
      };
    } catch (error) {
      console.error('Error creating WebSocket:', error);
      
      // Notify all handlers of the error
      const errorMessage: WebSocketMessage = {
        type: 'error',
        data: { 
          message: `Failed to create WebSocket connection: ${error instanceof Error ? error.message : 'Unknown error'}` 
        }
      };
      this.messageHandlers.forEach(handler => handler(errorMessage));
      
      this.attemptReconnect();
    }
  }

  private attemptReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
      
      setTimeout(() => {
        this.connect();
        this.reconnectTimeout *= 2; // Exponential backoff
      }, this.reconnectTimeout);
    } else {
      console.error('Max reconnection attempts reached');
    }
  }

  public uploadDocument(file: File) {
    return new Promise<string>((resolve, reject) => {
      if (this.ws?.readyState !== WebSocket.OPEN) {
        reject(new Error('WebSocket is not connected'));
        return;
      }

      const reader = new FileReader();
      reader.onload = () => {
        const base64String = reader.result?.toString().split(',')[1];
        if (base64String) {
          const message = JSON.stringify({
            type: 'document_upload',
            data: {
              filename: file.name,
              content: base64String,
            },
          });
          
          // Set up a one-time handler for the upload response
          const handleUploadResponse = (message: WebSocketMessage) => {
            if (message.type === 'upload_success') {
              resolve(message.data.filename);
              this.messageHandlers.delete(handleUploadResponse);
            } else if (message.type === 'error') {
              reject(new Error(message.data.message));
              this.messageHandlers.delete(handleUploadResponse);
            }
          };
          
          this.messageHandlers.add(handleUploadResponse);
          this.ws?.send(message);
        } else {
          reject(new Error('Failed to read file'));
        }
      };
      
      reader.onerror = () => {
        reject(new Error('Failed to read file'));
      };
      
      reader.readAsDataURL(file);
    });
  }

  public uploadMultipleDocuments(files: File[]) {
    return Promise.all(files.map(file => this.uploadDocument(file)));
  }

  public verifyDocument(filename: string | string[]) {
    if (this.ws?.readyState !== WebSocket.OPEN) {
      throw new Error('WebSocket is not connected');
    }
    
    // Reset steps when starting a new verification
    this.steps = [];
    
    const message = JSON.stringify({
      type: 'verify_document',
      filename: filename, // Can be a string or array of strings
    });
    
    this.ws.send(message);
  }

  public getSteps(): Step[] {
    return [...this.steps];
  }

  public subscribe(handler: MessageHandler) {
    this.messageHandlers.add(handler);
    return () => this.messageHandlers.delete(handler);
  }

  public disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  public getClientId(): string | null {
    return this.clientId;
  }

  public setClientId(id: string): void {
    this.clientId = id;
  }
}

export const websocketService = new WebSocketService(); 