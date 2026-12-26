import React, { useRef, useState, useEffect } from 'react';
import { api, getWebSocketUrl } from '../services/api';
import { Bridge } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Camera, Play, Square, Clock, Save, Scan, CheckCircle2 } from 'lucide-react';

interface LiveDetectionItem {
  crack_id: string;
  confidence: number;
  bbox: [number, number, number, number];
  polygon?: number[][][];
  pixel_area?: number;
  severity: string;
}

export const LiveDetection: React.FC = () => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const loopRef = useRef<number | null>(null);

  const [bridges, setBridges] = useState<Bridge[]>([]);
  const [selectedBridgeId, setSelectedBridgeId] = useState<string>('');
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [fps, setFps] = useState<number>(0);
  const [latency, setLatency] = useState<number>(0);
  const [crackCount, setCrackCount] = useState<number>(0);
  const [prelimSeverity, setPrelimSeverity] = useState<string>('Minor');
  const [confidenceThreshold, setConfidenceThreshold] = useState<number>(0.25);
  const [performSegmentation, setPerformSegmentation] = useState<boolean>(true);
  const [sampleIntervalMs, setSampleIntervalMs] = useState<number>(200);
  const [statusMessage, setStatusMessage] = useState<string>('Camera standby. Click Start Camera to begin.');
  const [savedMsg, setSavedMsg] = useState<string>('');
  const [saving, setSaving] = useState<boolean>(false);

  useEffect(() => {
    Promise.all([api.getBridges(), api.getRuntimeConfig()])
      .then(([bList, cfg]) => {
        setBridges(bList || []);
        if (bList && bList.length > 0) setSelectedBridgeId(bList[0].id.toString());
        if (cfg?.default_confidence_threshold) setConfidenceThreshold(cfg.default_confidence_threshold);
        if (cfg?.live_sample_interval_ms) setSampleIntervalMs(cfg.live_sample_interval_ms);
      })
      .catch(console.error);
    return () => stopCamera();
  }, []);

  const startCamera = async () => {
    try {
      setSavedMsg('');
      setStatusMessage('Requesting camera permissions...');
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'environment' },
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setIsStreaming(true);
      setStatusMessage('Camera active. Connecting WebSocket...');

      const token = localStorage.getItem('token') || '';
      const wsUrl = getWebSocketUrl(`/api/detection/live?token=${encodeURIComponent(token)}`);
      const ws = new WebSocket(wsUrl);

      ws.onopen = () => setStatusMessage('Live inference active.');
      ws.onmessage = (event) => {
        try {
          const res = JSON.parse(event.data);
          setLatency(res.processing_time_ms || 0);
          setFps(res.fps || 0);
          setCrackCount(res.crack_count || 0);
          setPrelimSeverity(res.preliminary_severity || 'Minor');
          drawDetections(res.detections || []);
        } catch (e) {
          console.error('WS parse error:', e);
        }
      };
      ws.onerror = () => setStatusMessage('WebSocket connection error.');
      ws.onclose = () => {
        if (isStreaming) setStatusMessage('WebSocket disconnected.');
      };

      wsRef.current = ws;
      startSamplingLoop(ws);
    } catch (err: any) {
      setStatusMessage(`Camera unavailable: ${err.message}`);
    }
  };

  const stopCamera = () => {
    if (loopRef.current) {
      clearInterval(loopRef.current);
      loopRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (videoRef.current && videoRef.current.srcObject) {
      const stream = videoRef.current.srcObject as MediaStream;
      stream.getTracks().forEach((track) => track.stop());
      videoRef.current.srcObject = null;
    }
    if (overlayCanvasRef.current) {
      const ctx = overlayCanvasRef.current.getContext('2d');
      if (ctx) ctx.clearRect(0, 0, overlayCanvasRef.current.width, overlayCanvasRef.current.height);
    }
    setIsStreaming(false);
    setStatusMessage('Camera stopped.');
  };

  const startSamplingLoop = (ws: WebSocket) => {
    loopRef.current = window.setInterval(() => {
      if (!videoRef.current || !canvasRef.current || ws.readyState !== WebSocket.OPEN) return;
      const video = videoRef.current;
      const canvas = canvasRef.current;
      if (video.videoWidth === 0 || video.videoHeight === 0) return;

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      const frameData = canvas.toDataURL('image/jpeg', 0.65);

      ws.send(JSON.stringify({
        frame_data: frameData,
        timestamp: Date.now(),
        conf_threshold: confidenceThreshold,
        perform_segmentation: performSegmentation,
      }));
    }, sampleIntervalMs);
  };

  const drawDetections = (detections: LiveDetectionItem[]) => {
    if (!overlayCanvasRef.current || !videoRef.current) return;
    const canvas = overlayCanvasRef.current;
    const video = videoRef.current;

    canvas.width = video.clientWidth;
    canvas.height = video.clientHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const scaleX = canvas.width / (video.videoWidth || 1);
    const scaleY = canvas.height / (video.videoHeight || 1);

    detections.forEach((det) => {
      const [x1, y1, x2, y2] = det.bbox;
      const sx1 = x1 * scaleX;
      const sy1 = y1 * scaleY;
      const sx2 = x2 * scaleX;
      const sy2 = y2 * scaleY;
      const color = det.severity === 'Major' ? '#dc2626' : det.severity === 'Moderate' ? '#d97706' : '#2563eb';

      // Draw segmentation mask polygons
      if (det.polygon && det.polygon.length > 0) {
        ctx.fillStyle = 'rgba(0, 230, 255, 0.35)';
        ctx.strokeStyle = '#00e6ff';
        ctx.lineWidth = 1.5;
        det.polygon.forEach((poly) => {
          if (poly.length < 3) return;
          ctx.beginPath();
          ctx.moveTo(poly[0][0] * scaleX, poly[0][1] * scaleY);
          for (let i = 1; i < poly.length; i++) {
            ctx.lineTo(poly[i][0] * scaleX, poly[i][1] * scaleY);
          }
          ctx.closePath();
          ctx.fill();
          ctx.stroke();
        });
      }

      // Draw bounding box
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.strokeRect(sx1, sy1, sx2 - sx1, sy2 - sy1);

      ctx.fillStyle = color;
      const label = `${det.crack_id} (${det.confidence.toFixed(2)})`;
      ctx.font = 'bold 11px sans-serif';
      const textWidth = ctx.measureText(label).width;
      ctx.fillRect(sx1, Math.max(0, sy1 - 20), textWidth + 8, 20);
      ctx.fillStyle = '#ffffff';
      ctx.fillText(label, sx1 + 4, Math.max(14, sy1 - 5));
    });
  };

  const captureAndSaveInspection = async () => {
    if (!videoRef.current || !canvasRef.current) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (video.videoWidth === 0) return;

    setSaving(true);
    setSavedMsg('');
    try {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      const blob: Blob | null = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.9));
      if (!blob) return;

      const formData = new FormData();
      formData.append('file', blob, `live_capture_${Date.now()}.jpg`);
      formData.append('conf_threshold', confidenceThreshold.toString());
      formData.append('method', 'Live Camera');
      if (selectedBridgeId) formData.append('bridge_id', selectedBridgeId);

      const res = await api.detectImage(formData);
      if (res.inspection) {
        setSavedMsg(`Saved Inspection #${res.inspection.inspection_id} (${res.crack_count} cracks)`);
      } else {
        setSavedMsg(`Captured snapshot analyzed (${res.crack_count} cracks)`);
      }
    } catch (err: any) {
      alert(err.message || 'Failed to save snapshot');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Live Camera Crack Detection</h2>
          <p className="text-xs text-slate-500 mt-1">Real-time webcam capture via browser getUserMedia and backend WebSocket inference.</p>
        </div>

        <div className="flex items-center space-x-3">
          {!isStreaming ? (
            <button
              onClick={startCamera}
              className="inline-flex items-center px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-sm"
            >
              <Play className="w-4 h-4 mr-1.5" /> Start Camera
            </button>
          ) : (
            <>
              <button
                onClick={captureAndSaveInspection}
                disabled={saving}
                className="inline-flex items-center px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm"
              >
                <Save className="w-4 h-4 mr-1.5" /> {saving ? 'Saving...' : 'Capture & Save Inspection'}
              </button>
              <button
                onClick={stopCamera}
                className="inline-flex items-center px-3 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-xs font-semibold shadow-sm"
              >
                <Square className="w-4 h-4 mr-1.5" /> Stop Stream
              </button>
            </>
          )}
        </div>
      </div>

      {savedMsg && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-2.5 rounded-lg text-xs font-semibold flex items-center">
          <CheckCircle2 className="w-4 h-4 mr-2" /> {savedMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-3 bg-slate-950 rounded-xl overflow-hidden border border-slate-800 relative flex items-center justify-center min-h-[460px] shadow-lg">
          <video ref={videoRef} muted playsInline className="w-full h-auto max-h-[500px] object-contain" />
          <canvas ref={overlayCanvasRef} className="absolute inset-0 pointer-events-none w-full h-full" />
          <canvas ref={canvasRef} className="hidden" />

          {!isStreaming && (
            <div className="text-center p-8 text-slate-500">
              <Camera className="w-12 h-12 mx-auto mb-3 opacity-30 text-slate-400" />
              <p className="text-sm font-semibold text-slate-400">Live Feed Inactive</p>
              <p className="text-xs mt-1 max-w-sm mx-auto">{statusMessage}</p>
            </div>
          )}

          {isStreaming && (
            <div className="absolute top-4 left-4 flex flex-wrap gap-2 pointer-events-none">
              <span className="px-2.5 py-1 rounded bg-black/75 text-[11px] font-mono text-emerald-400 flex items-center border border-emerald-500/30">
                <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-ping" />
                {fps} FPS
              </span>
              <span className="px-2.5 py-1 rounded bg-black/75 text-[11px] font-mono text-blue-400 flex items-center border border-blue-500/30">
                <Clock className="w-3 h-3 mr-1" />
                {latency.toFixed(0)} ms
              </span>
              <span className={`px-2.5 py-1 rounded bg-black/75 text-[11px] font-bold flex items-center border ${
                prelimSeverity === 'Major' ? 'text-red-400 border-red-500/40' : prelimSeverity === 'Moderate' ? 'text-amber-400 border-amber-500/40' : 'text-emerald-400 border-emerald-500/40'
              }`}>
                {crackCount} Crack(s) | {prelimSeverity}
              </span>
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center">
              <Scan className="w-4 h-4 mr-1.5 text-blue-600" /> Stream Controls
            </h3>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Save Captures To Bridge</label>
              <select
                value={selectedBridgeId}
                onChange={(e) => setSelectedBridgeId(e.target.value)}
                className="w-full p-2 border border-slate-200 rounded-lg text-xs bg-white"
              >
                {bridges.map((b) => (
                  <option key={b.id} value={b.id}>{b.name} ({b.bridge_id})</option>
                ))}
              </select>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                <span>Inference Interval:</span>
                <span className="font-mono text-blue-600">{sampleIntervalMs} ms</span>
              </div>
              <input
                type="range"
                min="100"
                max="1000"
                step="50"
                value={sampleIntervalMs}
                onChange={(e) => setSampleIntervalMs(parseInt(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                <span>Confidence Threshold:</span>
                <span className="font-mono text-blue-600">{confidenceThreshold.toFixed(2)}</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.80"
                step="0.05"
                value={confidenceThreshold}
                onChange={(e) => setConfidenceThreshold(parseFloat(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer"
              />
            </div>

            <label className="flex items-center space-x-2 text-xs font-medium text-slate-700 cursor-pointer pt-1">
              <input
                type="checkbox"
                checked={performSegmentation}
                onChange={(e) => setPerformSegmentation(e.target.checked)}
                className="rounded text-blue-600"
              />
              <span>Live Segmentation Polygon Overlays</span>
            </label>
          </div>
        </div>
      </div>
    </div>
  );
};
