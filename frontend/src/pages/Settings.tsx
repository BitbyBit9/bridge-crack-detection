import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Settings as SettingsIcon, Server, Save, CheckCircle, Users, GraduationCap } from 'lucide-react';

export const Settings: React.FC = () => {
  const [confThreshold, setConfThreshold] = useState<number>(0.25);
  const [liveInterval, setLiveInterval] = useState<number>(200);
  const [mmPerPixel, setMmPerPixel] = useState<string>('');
  const [status, setStatus] = useState<any | null>(null);
  const [saved, setSaved] = useState<boolean>(false);

  useEffect(() => {
    Promise.all([api.getRuntimeConfig(), api.getModelStatus()])
      .then(([cfg, st]) => {
        if (cfg) {
          setConfThreshold(cfg.default_confidence_threshold);
          setLiveInterval(cfg.live_sample_interval_ms);
          if (cfg.default_mm_per_pixel) setMmPerPixel(cfg.default_mm_per_pixel.toString());
        }
        setStatus(st);
      })
      .catch(console.error);
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateRuntimeConfig({
        default_confidence_threshold: confThreshold,
        live_sample_interval_ms: liveInterval,
        default_mm_per_pixel: mmPerPixel ? parseFloat(mmPerPixel) : null,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err: any) {
      alert(err.message || 'Failed to save configuration');
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div>
        <h2 className="text-xl font-bold text-slate-800">System Configuration & Parameters</h2>
        <p className="text-xs text-slate-500 mt-1">Persisted inference thresholds, live camera sampling interval, and system environment status.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <form onSubmit={handleSave} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-5">
            <h3 className="text-sm font-bold text-slate-800 flex items-center">
              <SettingsIcon className="w-4 h-4 mr-2 text-blue-600" /> Computer Vision & Stream Preferences
            </h3>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                <span>Default Detection Confidence Threshold:</span>
                <span className="font-mono text-blue-600">{confThreshold.toFixed(2)}</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.80"
                step="0.05"
                value={confThreshold}
                onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                <span>Live Camera Sample Interval:</span>
                <span className="font-mono text-blue-600">{liveInterval} ms ({(1000 / liveInterval).toFixed(1)} FPS)</span>
              </div>
              <input
                type="range"
                min="100"
                max="1000"
                step="50"
                value={liveInterval}
                onChange={(e) => setLiveInterval(parseInt(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Default Physical Scale (mm/pixel)</label>
              <input
                type="number"
                step="0.01"
                placeholder="Leave blank if uncalibrated"
                value={mmPerPixel}
                onChange={(e) => setMmPerPixel(e.target.value)}
                className="w-full p-2 border border-slate-200 rounded-lg text-xs"
              />
            </div>

            <div className="pt-2 flex items-center justify-between">
              {saved ? (
                <span className="text-xs font-semibold text-emerald-600 flex items-center">
                  <CheckCircle className="w-4 h-4 mr-1" /> Saved to Backend Config
                </span>
              ) : <div />}
              <button
                type="submit"
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold flex items-center shadow-sm"
              >
                <Save className="w-4 h-4 mr-1.5" /> Save Configuration
              </button>
            </div>
          </form>

          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-800 flex items-center">
              <GraduationCap className="w-4 h-4 mr-2 text-blue-600" /> Academic Project Details
            </h3>

            <div className="grid grid-cols-2 gap-4 text-xs">
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-[10px] text-slate-400 font-semibold uppercase">Project Title</span>
                <div className="font-bold text-slate-800 mt-0.5">AI-Based Bridge Crack Detection & Severity Assessment</div>
              </div>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-[10px] text-slate-400 font-semibold uppercase">Group ID & Year</span>
                <div className="font-bold text-slate-800 mt-0.5">Group B14 | Academic Year 2026–2027</div>
              </div>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-[10px] text-slate-400 font-semibold uppercase">Institution</span>
                <div className="font-bold text-slate-800 mt-0.5">PES Modern College of Engineering, Pune</div>
              </div>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <span className="text-[10px] text-slate-400 font-semibold uppercase">University & Guide</span>
                <div className="font-bold text-slate-800 mt-0.5">SPPU | Guide: Prof. Dr. B. Phulpagar</div>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-100">
              <span className="text-xs font-bold text-slate-700 flex items-center mb-2">
                <Users className="w-3.5 h-3.5 mr-1 text-slate-500" /> Project Team Members:
              </span>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-2 text-xs text-slate-600">
                <div className="bg-slate-50 p-2 rounded">Tanmay Ade — <strong className="text-blue-600">42201</strong></div>
                <div className="bg-slate-50 p-2 rounded">Yash Bade — <strong className="text-blue-600">42203</strong></div>
                <div className="bg-slate-50 p-2 rounded">Bhavesh Chavan — <strong className="text-blue-600">42210</strong></div>
                <div className="bg-slate-50 p-2 rounded">Ganesh Jadhav — <strong className="text-blue-600">42221</strong></div>
                <div className="bg-slate-50 p-2 rounded">Paras Pathare — <strong className="text-blue-600">42250</strong></div>
              </div>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3 text-xs">
            <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider flex items-center">
              <Server className="w-4 h-4 mr-1.5 text-blue-600" /> Live System Status
            </h4>
            <div className="space-y-2">
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Detector</span>
                <span className="font-semibold text-slate-800">{status?.detector_backend || 'Loading...'}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Segmenter</span>
                <span className="font-semibold text-slate-800">{status?.segmenter_backend || 'Loading...'}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Compute Device</span>
                <span className="font-semibold text-slate-800">{status?.device || 'cpu'}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Vector DB</span>
                <span className="font-semibold text-slate-800">{status?.rag_vector_backend || 'qdrant'}</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-slate-500">Gemini LLM</span>
                <span className="font-semibold text-blue-600">{status?.rag_llm_configured ? 'Active' : 'API Key Missing'}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
