import React, { useState, useEffect } from 'react';
import { api, toBackendUrl } from '../services/api';
import { Bridge } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Video, Play, Download, Film, Activity, CheckCircle2 } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export const VideoAnalysis: React.FC = () => {
  const [bridges, setBridges] = useState<Bridge[]>([]);
  const [selectedBridgeId, setSelectedBridgeId] = useState<string>('');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [sampleRate, setSampleRate] = useState<number>(5);
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<any | null>(null);

  useEffect(() => {
    api.getBridges()
      .then((bList) => {
        setBridges(bList || []);
        if (bList && bList.length > 0) setSelectedBridgeId(bList[0].id.toString());
      })
      .catch(console.error);
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const f = e.target.files[0];
      setFile(f);
      setPreviewUrl(URL.createObjectURL(f));
      setResult(null);
    }
  };

  const handleProcessVideo = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('sample_rate', sampleRate.toString());
      formData.append('conf_threshold', '0.25');
      if (selectedBridgeId) formData.append('bridge_id', selectedBridgeId);

      const data = await api.detectVideo(formData);
      setResult(data);
    } catch (err: any) {
      alert(err.message || 'Error processing video');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div>
        <h2 className="text-xl font-bold text-slate-800">Bridge Video Crack Inspection</h2>
        <p className="text-xs text-slate-500 mt-1">Upload bridge video recordings for sampled frame extraction, timestamped crack tracking, and annotated output export.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-800 flex items-center">
              <Video className="w-4 h-4 mr-2 text-blue-600" /> Video Ingestion
            </h3>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Target Bridge Asset</label>
              <select
                value={selectedBridgeId}
                onChange={(e) => setSelectedBridgeId(e.target.value)}
                className="w-full p-2 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="">Analysis Only</option>
                {bridges.map((b) => (
                  <option key={b.id} value={b.id}>{b.name} ({b.bridge_id})</option>
                ))}
              </select>
            </div>

            <label className="border-2 border-dashed border-slate-300 hover:border-blue-500 rounded-xl p-6 flex flex-col items-center justify-center cursor-pointer transition-colors bg-slate-50/50">
              <Film className="w-8 h-8 text-slate-400 mb-2" />
              <span className="text-xs font-semibold text-slate-700">Select Bridge Video</span>
              <span className="text-[10px] text-slate-400 mt-1">MP4, MOV, AVI, MKV</span>
              <input type="file" accept=".mp4,.mov,.avi,.mkv" onChange={handleFileChange} className="hidden" />
            </label>

            {file && (
              <div className="text-xs text-slate-600 bg-blue-50 p-2.5 rounded-lg border border-blue-200 flex items-center justify-between">
                <span className="truncate max-w-[180px] font-medium">{file.name}</span>
                <span className="text-[10px] text-blue-700 font-bold">{(file.size / (1024 * 1024)).toFixed(1)} MB</span>
              </div>
            )}

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                <span>Frame Sampling Interval:</span>
                <span className="font-mono text-blue-600">Every {sampleRate} frames</span>
              </div>
              <input
                type="range"
                min="1"
                max="15"
                step="1"
                value={sampleRate}
                onChange={(e) => setSampleRate(parseInt(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer"
              />
            </div>

            <button
              disabled={!file || loading}
              onClick={handleProcessVideo}
              className={`w-full py-2.5 rounded-lg text-xs font-bold text-white shadow-sm flex items-center justify-center space-x-2 ${
                !file || loading ? 'bg-slate-300 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'
              }`}
            >
              <Play className="w-4 h-4 mr-1" />
              <span>{loading ? 'Processing Frames...' : 'Execute Video Analysis'}</span>
            </button>
          </div>

          {result && (
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
              <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Video Summary</h4>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Sampled Frames</span>
                  <span className="font-bold text-slate-700">{result.sampled_frames} / {result.total_frames}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Total Crack Instances</span>
                  <span className="font-bold text-blue-600">{result.total_crack_instances}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Processing Time</span>
                  <span className="font-mono text-slate-700">{result.processing_time_sec} s</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-slate-500">Overall Severity</span>
                  <span className={`font-bold ${result.overall_severity === 'Major' ? 'text-red-600' : 'text-amber-600'}`}>
                    {result.overall_severity}
                  </span>
                </div>
              </div>

              {result.inspection && (
                <div className="text-[11px] bg-emerald-50 border border-emerald-200 text-emerald-800 p-2 rounded flex items-center">
                  <CheckCircle2 className="w-4 h-4 mr-1.5" /> Saved Inspection #{result.inspection.inspection_id}
                </div>
              )}

              <a
                href={toBackendUrl(result.annotated_video_url)}
                download
                className="mt-2 w-full py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-lg text-xs flex items-center justify-center space-x-1.5"
              >
                <Download className="w-4 h-4" />
                <span>Download Annotated Video</span>
              </a>
            </div>
          )}
        </div>

        <div className="lg:col-span-2 space-y-4">
          {previewUrl && (
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <h3 className="text-xs font-bold text-slate-700 mb-2">Source Video Preview</h3>
              <video src={previewUrl} controls className="w-full max-h-[280px] rounded bg-black" />
            </div>
          )}

          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <h3 className="text-sm font-bold text-slate-800 mb-4 flex items-center">
              <Activity className="w-4 h-4 mr-2 text-blue-600" />
              Temporal Defect Density (Cracks vs Timestamp)
            </h3>
            {result && result.frame_timeline?.length > 0 ? (
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={result.frame_timeline}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="timestamp_sec" unit="s" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="crack_count" stroke="#2563eb" strokeWidth={2} dot={{ r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="h-48 flex flex-col items-center justify-center text-slate-400 bg-slate-50 rounded-lg border border-slate-100">
                <Film className="w-10 h-10 mb-2 opacity-40" />
                <p className="text-xs">Timeline chart plots defect counts per sampled timestamp after analysis.</p>
              </div>
            )}
          </div>

          {result?.keyframe_snapshots?.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-800 mb-3">Detected Keyframe Thumbnails</h3>
              <div className="grid grid-cols-2 gap-3">
                {result.keyframe_snapshots.map((snap: any) => (
                  <div key={snap.frame} className="border border-slate-200 rounded-lg overflow-hidden bg-slate-900">
                    <img src={toBackendUrl(snap.url)} alt={`Frame ${snap.frame}`} className="w-full h-36 object-cover" />
                    <div className="p-2 bg-white text-[11px] flex justify-between">
                      <span className="font-semibold">Frame {snap.frame} ({snap.timestamp_sec}s)</span>
                      <span className="text-blue-600 font-bold">{snap.crack_count} crack(s)</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
