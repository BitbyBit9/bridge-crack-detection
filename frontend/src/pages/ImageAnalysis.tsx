import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Bridge, ImageAnalysisResponse } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Upload, Download, Layers, Zap, Scale, CheckCircle2 } from 'lucide-react';

export const ImageAnalysis: React.FC = () => {
  const [bridges, setBridges] = useState<Bridge[]>([]);
  const [selectedBridgeId, setSelectedBridgeId] = useState<string>('');
  const [inspectorName, setInspectorName] = useState<string>('Field Engineer');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [confThreshold, setConfThreshold] = useState<number>(0.25);
  const [mmPerPixel, setMmPerPixel] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<any | null>(null);
  const [activeTab, setActiveTab] = useState<'annotated' | 'mask' | 'original'>('annotated');

  useEffect(() => {
    Promise.all([api.getBridges(), api.getRuntimeConfig()])
      .then(([bList, cfg]) => {
        setBridges(bList || []);
        if (bList && bList.length > 0) setSelectedBridgeId(bList[0].id.toString());
        if (cfg?.default_confidence_threshold) setConfThreshold(cfg.default_confidence_threshold);
        if (cfg?.default_mm_per_pixel) setMmPerPixel(cfg.default_mm_per_pixel.toString());
      })
      .catch(console.error);
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selected = e.target.files[0];
      setFile(selected);
      setPreviewUrl(URL.createObjectURL(selected));
      setResult(null);
    }
  };

  const handleAnalyze = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('conf_threshold', confThreshold.toString());
      formData.append('inspector_name', inspectorName);
      if (mmPerPixel) formData.append('mm_per_pixel', mmPerPixel);
      if (selectedBridgeId) formData.append('bridge_id', selectedBridgeId);

      const data = await api.detectImage(formData);
      setResult(data);
    } catch (err: any) {
      alert(err.message || 'Error running crack detection');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div>
        <h2 className="text-xl font-bold text-slate-800">Image Crack Detection & Segmentation</h2>
        <p className="text-xs text-slate-500 mt-1">Upload bridge imagery (JPG/PNG) for automated crack localization, pixel segmentation, morphometry, and database storage.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-800 flex items-center">
              <Upload className="w-4 h-4 mr-2 text-blue-600" /> Image Ingestion & Target Asset
            </h3>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Target Bridge Asset</label>
              <select
                value={selectedBridgeId}
                onChange={(e) => setSelectedBridgeId(e.target.value)}
                className="w-full p-2 border border-slate-200 rounded-lg text-xs bg-white"
              >
                <option value="">Analysis Only (Do Not Save Record)</option>
                {bridges.map((b) => (
                  <option key={b.id} value={b.id}>{b.name} ({b.bridge_id})</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Inspector Name</label>
              <input
                value={inspectorName}
                onChange={(e) => setInspectorName(e.target.value)}
                className="w-full p-2 border border-slate-200 rounded-lg text-xs"
              />
            </div>

            <label className="border-2 border-dashed border-slate-300 hover:border-blue-500 rounded-xl p-6 flex flex-col items-center justify-center cursor-pointer transition-colors bg-slate-50/50">
              <Upload className="w-8 h-8 text-slate-400 mb-2" />
              <span className="text-xs font-semibold text-slate-700">Click to select bridge image</span>
              <span className="text-[10px] text-slate-400 mt-1">JPG, JPEG or PNG (max 25 MB)</span>
              <input type="file" accept=".jpg,.jpeg,.png" onChange={handleFileChange} className="hidden" />
            </label>

            {file && (
              <div className="text-xs text-slate-600 bg-blue-50 p-2.5 rounded-lg border border-blue-200 flex items-center justify-between">
                <span className="truncate max-w-[180px] font-medium">{file.name}</span>
                <span className="text-[10px] text-blue-700 font-bold">{(file.size / (1024 * 1024)).toFixed(2)} MB</span>
              </div>
            )}

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-700 mb-1">
                <span>Detection Confidence:</span>
                <span className="font-mono text-blue-600">{confThreshold.toFixed(2)}</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.90"
                step="0.05"
                value={confThreshold}
                onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1 flex items-center">
                <Scale className="w-3.5 h-3.5 mr-1 text-slate-500" />
                Physical Scale Calibration (mm/pixel)
              </label>
              <input
                type="number"
                step="0.01"
                placeholder="Uncalibrated (optional e.g. 0.15)"
                value={mmPerPixel}
                onChange={(e) => setMmPerPixel(e.target.value)}
                className="w-full p-2 border border-slate-200 rounded-lg text-xs"
              />
              <p className="text-[10px] text-slate-400 mt-1">
                Leave empty if uncalibrated; pixel measurements are shown separately from calibrated mm.
              </p>
            </div>

            <button
              disabled={!file || loading}
              onClick={handleAnalyze}
              className={`w-full py-2.5 rounded-lg text-xs font-bold text-white shadow-sm flex items-center justify-center space-x-2 transition-all ${
                !file || loading ? 'bg-slate-300 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'
              }`}
            >
              <Zap className="w-4 h-4 mr-1" />
              <span>{loading ? 'Running Crack Detection...' : 'Execute Analysis'}</span>
            </button>
          </div>

          {result && (
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
              <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Processing Summary</h4>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                  <span className="text-[10px] text-slate-400">Detector Latency</span>
                  <div className="font-mono font-bold text-slate-800 text-sm">{result.detection_latency_ms} ms</div>
                </div>
                <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                  <span className="text-[10px] text-slate-400">Total Processing</span>
                  <div className="font-mono font-bold text-slate-800 text-sm">{result.processing_time_ms} ms</div>
                </div>
              </div>
              {result.inspection && (
                <div className="text-[11px] bg-emerald-50 border border-emerald-200 text-emerald-800 p-2.5 rounded-lg flex items-center">
                  <CheckCircle2 className="w-4 h-4 mr-1.5 flex-shrink-0" />
                  Saved as Inspection #{result.inspection.inspection_id}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="lg:col-span-2 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex flex-col">
            <div className="px-5 py-3 border-b border-slate-100 flex items-center justify-between">
              <div className="flex space-x-2">
                <button
                  onClick={() => setActiveTab('annotated')}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${activeTab === 'annotated' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
                >
                  Annotated + Segmentation
                </button>
                <button
                  onClick={() => setActiveTab('mask')}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${activeTab === 'mask' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
                >
                  Binary Mask
                </button>
                <button
                  onClick={() => setActiveTab('original')}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${activeTab === 'original' ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
                >
                  Original
                </button>
              </div>

              {result && (
                <div className="flex items-center space-x-2">
                  <a
                    href={result.annotated_image_b64}
                    download={`detected_${result.filename}`}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:text-blue-600 bg-slate-50 rounded border border-slate-200 flex items-center"
                  >
                    <Download className="w-3.5 h-3.5 mr-1" /> Annotated
                  </a>
                  <a
                    href={result.mask_image_b64}
                    download={`mask_${result.filename}.png`}
                    className="px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:text-blue-600 bg-slate-50 rounded border border-slate-200 flex items-center"
                  >
                    <Download className="w-3.5 h-3.5 mr-1" /> Mask
                  </a>
                </div>
              )}
            </div>

            <div className="p-4 bg-slate-900 flex items-center justify-center min-h-[420px] max-h-[500px] overflow-hidden">
              {result ? (
                <img
                  src={activeTab === 'annotated' ? result.annotated_image_b64 : activeTab === 'mask' ? result.mask_image_b64 : previewUrl || ''}
                  alt="Crack Analysis"
                  className="max-h-[480px] max-w-full object-contain rounded"
                />
              ) : previewUrl ? (
                <img src={previewUrl} alt="Preview" className="max-h-[480px] max-w-full object-contain rounded opacity-85" />
              ) : (
                <div className="text-center text-slate-500 py-16">
                  <Layers className="w-12 h-12 mx-auto mb-3 opacity-40 text-slate-400" />
                  <p className="text-xs">Upload a bridge concrete image to inspect detections and pixel masks.</p>
                </div>
              )}
            </div>
          </div>

          {result && (
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
              <div className="flex justify-between items-center">
                <div>
                  <h3 className="text-sm font-bold text-slate-800">Defect Inventory ({result.crack_count} Cracks Found)</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {result.calibrated ? 'Physical calibration applied.' : 'Physical calibration unavailable — displaying pixel measurements.'}
                  </p>
                </div>
                <span className={`px-3 py-1 rounded text-xs font-bold ${
                  result.aggregate_severity.overall_category === 'Major'
                    ? 'bg-red-50 text-red-700 border border-red-200'
                    : result.aggregate_severity.overall_category === 'Moderate'
                    ? 'bg-amber-50 text-amber-700 border border-amber-200'
                    : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                }`}>
                  Overall: {result.aggregate_severity.overall_category}
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                    <tr>
                      <th className="py-2.5 px-3">Crack ID</th>
                      <th className="py-2.5 px-3">Conf</th>
                      <th className="py-2.5 px-3">Pixel Area</th>
                      <th className="py-2.5 px-3">Pixel Length / Width</th>
                      {result.calibrated && <th className="py-2.5 px-3">Calibrated (mm)</th>}
                      <th className="py-2.5 px-3">Severity</th>
                      <th className="py-2.5 px-3">Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {result.detections.map((det: any) => (
                      <tr key={det.crack_id} className="hover:bg-slate-50">
                        <td className="py-2.5 px-3 font-mono font-bold text-blue-700">{det.crack_id}</td>
                        <td className="py-2.5 px-3">{det.confidence.toFixed(2)}</td>
                        <td className="py-2.5 px-3">{det.pixel_area} px²</td>
                        <td className="py-2.5 px-3">{det.pixel_length} px / {det.pixel_width} px</td>
                        {result.calibrated && (
                          <td className="py-2.5 px-3 font-semibold text-blue-700">
                            {det.physical_length_mm} mm / {det.physical_width_mm} mm
                          </td>
                        )}
                        <td className="py-2.5 px-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            det.severity?.category === 'Major'
                              ? 'bg-red-50 text-red-700 border border-red-200'
                              : det.severity?.category === 'Moderate'
                              ? 'bg-amber-50 text-amber-700 border border-amber-200'
                              : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          }`}>
                            {det.severity?.category || 'Minor'}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-[11px] text-slate-500 max-w-[200px] truncate" title={det.severity?.reason}>
                          {det.severity?.reason}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
