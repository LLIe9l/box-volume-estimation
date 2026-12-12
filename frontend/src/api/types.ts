/**
 * Типы API, синхронизированные с backend/app/schemas.py.
 */

export interface HealthResponse {
  status: string;
  detector: string;
  model_name: string | null;
}

export interface PredictRequest {
  file: File;
  height_cm: number;
  px_per_cm: number;
  conf_threshold?: number;
}

export interface Detection {
  id: number;
  class_name: string;
  confidence: number;
  bbox: [number, number, number, number];
  width_px: number;
  length_px: number;
  width_cm: number;
  length_cm: number;
  volume_cm3: number;
}

export interface PredictResponse {
  image_width: number;
  image_height: number;
  height_cm: number;
  px_per_cm: number;
  count: number;
  detections: Detection[];
}

export interface ValidationErrorDetail {
  loc?: Array<string | number>;
  msg: string;
  type?: string;
}

export interface ErrorResponse {
  detail: string | ValidationErrorDetail[];
}
