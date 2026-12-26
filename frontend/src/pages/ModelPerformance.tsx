import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { AlertCircle, Cpu, CheckCircle2 } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export const ModelPerformance: React.FC = () => {
  const [metrics, setMetrics] = useState<any | null>(null);
  const [status, setStatus] = useState<any | null>(null);

  useEffect(() => {
    Promise.all([api.getModelMetrics(), api.getModelStatus()])
      .then(([m, s]) => {
        setMetrics(m);
        setStatus(s);
      })
      .catch(console.error);
  }, []);

  if (!metrics) {
    return <div className="text-xs text-slate-500 p-8">Loading model telemetry and benchmarks...</div>;
  }

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Model Evaluation & Runtime Telemetry</h2>
          <p className="text-xs text-slate-500 mt-1">Displays verified evaluation results from ml/evaluation/metrics.json and live inference runtime status.</p>
        </div>

        {status && (
          <div className="flex items-center space-x-2 text-xs font-mono bg-white border border-slate-200 px-3 py-1.5 rounded-lg shadow-sm">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="font-semibold text-slate-700">{status.detection_model}</span>
            <span className="text-slate-400">|</span>
            <span className="text-blue-600 font-bold">{status.device}</span>
          </div>
        )}
      </div>

      {/* Live Runtime Status */}
      {status && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
            <div className="text-[11px] font-semibold uppercase text-slate-500">Detector Backend</div>
            <div className="text-sm font-bold text-slate-800 mt-1">{status.detector_backend}</div>
            <div className="text-[11px] text-slate-500 mt-1">Weights present: {status.det_weights_present ? 'Yes' : 'No (Fallback)'}</div>
          </div>
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
            <div className="text-[11px] font-semibold uppercase text-slate-500">Segmenter Backend</div>
            <div className="text-sm font-bold text-slate-800 mt-1">{status.segmenter_backend}</div>
            <div className="text-[11px] text-slate-500 mt-1">Weights present: {status.seg_weights_present ? 'Yes' : 'No (Fallback)'}</div>
          </div>
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
            <div className="text-[11px] font-semibold uppercase text-slate-500">Session Inferences</div>
            <div className="text-xl font-bold text-blue-600 mt-1">{status.total_inferences_this_session}</div>
            <div className="text-[11px] text-slate-500 mt-1">Last latency: {status.last_inference_latency_ms} ms</div>
          </div>
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
            <div className="text-[11px] font-semibold uppercase text-slate-500">RAG Vector / LLM</div>
            <div className="text-sm font-bold text-slate-800 mt-1">{status.rag_vector_backend}</div>
            <div className="text-[11px] text-slate-500 mt-1">Gemini LLM: {status.rag_llm_configured ? 'Configured' : 'Key not set'}</div>
          </div>
        </div>
      )}

      {!metrics.evaluated ? (
        <div className="bg-white rounded-xl border border-amber-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center space-x-2 text-amber-800 font-bold text-sm">
            <AlertCircle className="w-5 h-5 text-amber-600" />
            <span>Model Evaluation Has Not Been Run Yet</span>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">{metrics.message}</p>
          <div className="bg-slate-900 text-slate-200 p-4 rounded-lg font-mono text-xs space-y-1">
            <div># 1. Train YOLO11 detection & segmentation on your annotated dataset</div>
            <div>python ml/training/train_yolo11.py --data ./ml/configs/bridge_crack.yaml</div>
            <div>python ml/segmentation_training/train_yolo11_seg.py --data ./ml/configs/bridge_crack_seg.yaml</div>
            <div className="pt-2"># 2. Run empirical evaluation on the held-out 15% test split</div>
            <div>python ml/evaluation/evaluate_models.py</div>
          </div>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Detection mAP@50</div>
              <div className="text-2xl font-bold text-blue-600">{(metrics.detection_metrics.mAP_50 * 100).toFixed(1)}%</div>
              <div className="text-[11px] text-slate-500 mt-1">mAP@50:95: {(metrics.detection_metrics.mAP_50_95 * 100).toFixed(1)}%</div>
            </div>
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Precision / Recall</div>
              <div className="text-2xl font-bold text-slate-800">
                {(metrics.detection_metrics.precision * 100).toFixed(1)}% / {(metrics.detection_metrics.recall * 100).toFixed(1)}%
              </div>
              <div className="text-[11px] text-slate-500 mt-1">F1-Score: {metrics.detection_metrics.f1_score}</div>
            </div>
            {metrics.segmentation_metrics && (
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Mask mAP@50</div>
                <div className="text-2xl font-bold text-indigo-600">{(metrics.segmentation_metrics.mask_mAP_50 * 100).toFixed(1)}%</div>
                <div className="text-[11px] text-slate-500 mt-1">Pixel F1: {metrics.segmentation_metrics.pixel_f1}</div>
              </div>
            )}
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Measured Latency</div>
              <div className="text-2xl font-bold text-emerald-600">{metrics.detection_metrics.inference_latency_ms} ms</div>
              <div className="text-[11px] text-slate-500 mt-1">Throughput: {metrics.detection_metrics.average_fps} FPS</div>
            </div>
          </div>

          {metrics.precision_recall_curve?.length > 0 && (
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
              <h3 className="text-sm font-bold text-slate-800 mb-4">Precision-Recall Curve</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={metrics.precision_recall_curve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="recall" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 1.05]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Area type="monotone" dataKey="precision" stroke="#2563eb" fill="#dbeafe" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
