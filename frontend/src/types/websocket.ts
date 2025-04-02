export interface Step {
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  timestamp: string;
  details?: string;
}

export interface StreamResponse {
  agent_name: string;
  instructions: string;
  steps: Step[];
  output: string;
  status_code: number;
}

export interface UploadSuccessResponse {
  filename: string;
  path: string;
  message: string;
}

export interface ErrorResponse {
  message: string;
}

export interface ConnectionStatusResponse {
  status: 'connected' | 'disconnected';
  code?: number;
  reason?: string;
}

export interface ValidationRequestData {
  general_verification: any;
  medical_verification: any;
  general_info: any;
  medical_info: any;
  step: Step;
}

export type WebSocketMessage =
  | { type: 'stream_response'; data: StreamResponse }
  | { type: 'step_update'; data: Step }
  | { type: 'upload_success'; data: UploadSuccessResponse }
  | { type: 'error'; data: ErrorResponse }
  | { type: 'connection_status'; data: ConnectionStatusResponse }
  | { type: 'validation_request'; data: ValidationRequestData }; 