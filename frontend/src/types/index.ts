export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface Bridge {
  id: number;
  bridge_id: string;
  name: string;
  location: string;
  bridge_type: string;
  material: string;
  description?: string;
  registration_date: string;
  inspection_count?: number;
  highest_severity?: 'None' | 'Minor' | 'Moderate' | 'Major';
}

export interface SeverityAssessment {
  id?: number;
  category: 'Minor' | 'Moderate' | 'Major';
  score: number;
  reason: string;
  evidence?: any;
  method?: string;
  is_overridden?: boolean;
  engineer_notes?: string;
  reviewer_name?: string;
  disclaimer?: string;
}

export interface DetectionResult {
  crack_id: string;
  confidence: number;
  bbox: [number, number, number, number]; // [x1, y1, x2, y2]
  pixel_area?: number;
  pixel_length?: number;
  pixel_width?: number;
  physical_length_mm?: number;
  physical_width_mm?: number;
  polygons?: number[][][];
  severity?: SeverityAssessment;
}

export interface ImageAnalysisResponse {
  success: boolean;
  filename: string;
  image_dimensions: { width: number; height: number };
  crack_count: number;
  detections: DetectionResult[];
  aggregate_severity: {
    overall_category: 'Minor' | 'Moderate' | 'Major';
    overall_score: number;
    summary: string;
    minor_count: number;
    moderate_count: number;
    major_count: number;
    total_defects: number;
  };
  processing_time_ms: number;
  detection_latency_ms: number;
  annotated_image_b64: string;
  mask_image_b64: string;
  annotated_file_url: string;
  mask_file_url: string;
  calibrated: boolean;
  disclaimer: string;
}

export interface Inspection {
  id: number;
  bridge_id: number;
  bridge_name?: string;
  inspector_name: string;
  inspection_date: string;
  method: string;
  status: string;
  overall_severity: 'Minor' | 'Moderate' | 'Major';
  crack_count: number;
  summary?: string;
}

export interface InspectionReport {
  id: number;
  inspection_id: number;
  report_number: string;
  title: string;
  generated_date: string;
  html_content?: string;
  ai_summary?: string;
  status: string;
}

export interface ModelMetrics {
  dataset_benchmarks: {
    test_images: number;
    validation_split: number;
    test_split: number;
  };
  detection_metrics: {
    precision: number;
    recall: number;
    f1_score: number;
    mean_iou: number;
    mAP_50: number;
    mAP_50_95: number;
    average_fps: number;
    inference_latency_ms: number;
  };
  segmentation_metrics: {
    mask_iou: number;
    dice_coefficient: number;
    pixel_precision: number;
    pixel_recall: number;
    pixel_f1: number;
  };
  confusion_matrix: {
    classes: string[];
    matrix: number[][];
  };
  precision_recall_curve: { recall: number; precision: number }[];
}

export interface ChatMessage {
  id?: number;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: any[];
  created_at?: string;
}

