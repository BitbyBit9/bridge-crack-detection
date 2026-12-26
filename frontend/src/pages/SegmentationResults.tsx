import React, { useState, useEffect } from 'react';
import { api, toBackendUrl } from '../services/api';
import { Inspection } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Scan, Info, Upload, Zap } from 'lucide-react';

export const SegmentationResults: React.FC = () => {
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [selectedInspId, setSelectedInspId] = useState<string>('');
  const [detail, setDetail] = useState<any | null>(null);
  const [quickResult, setQuickResult] = useState<any | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    api.getInspections()
      .then((list) => {
        setInspections(list || []);
        if (list && list.length > 0) setSelectedInspId(list[0].id.toString());
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedInspId) return;
    api.getInspection(parseInt(selectedInspId))
      .then((d) => setDetail(d))
      .catch(console.error);
  }, [selectedInspId]);

  const handleQuickSegment = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !e.target.files[0]) return;
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', e.target.files[0]);
      const res = await api.segmentImage(fd);
      setQuickResult(res);
    } catch (err: any) {
      alert(err.message || 'Segmentation failed');
    } finally {
      setLoading(false);
    }
  };

  const mediaWithMask = detail?.media?.find((m: any) => m.annotated_path);
  const annotatedUrl = mediaWithMask ? toBackendUrl(`/storage/detections/${mediaWithMask.annotated_path.split(/[\\/]/).pop()}`) : null;
  const rawMaskPath = detail?.detections?.find((d: any) => d.segmentation?.mask_path)?.segmentation?.mask_path;
  const maskPath = rawMaskPath ? toBackendUrl(rawMaskPath) : null;

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Pixel-Level Crack Segmentation & Morphometry</h2>
          <p className="text-xs text-slate-500 mt-1">Inspect stored binary masks, polygon contours, skeleton length, and distance-transform width estimates.</p>
        </div>

        <label className="inline-flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold cursor-pointer shadow-sm">
          <Upload className="w-4 h-4 mr-1.5" />
          <span>{loading ? 'Segmenting...' : 'Run Direct Mask Segmentation'}</span>
          <input type="file" accept=".jpg,.jpeg,.png" onChange={handleQuickSegment} className="hidden" />
        </label>
      </div>

      {quickResult && (
        <div className="bg-white rounded-xl border border-blue-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-800 flex items-center">
              <Zap className="w-4 h-4 mr-1.5 text-blue-600" /> Direct Segmentation Output ({quickResult.filename})
            </h3>
            <span className="text-xs font-semibold text-blue-700">{quickResult.crack_count} crack(s) segmented</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-900 rounded-lg p-3 flex flex-col items-center">
              <span className="text-[11px] text-slate-300 mb-2">Segmentation Overlay</span>
              <img src={quickResult.annotated_image_b64} alt="Overlay" className="max-h-72 object-contain rounded" />
            </div>
            <div className="bg-slate-900 rounded-lg p-3 flex flex-col items-center">
              <span className="text-[11px] text-slate-300 mb-2">Isolated Binary Mask</span>
              <img src={quickResult.mask_image_b64} alt="Binary Mask" className="max-h-72 object-contain rounded" />
            </div>
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-slate-800 flex items-center">
            <Scan className="w-4 h-4 mr-2 text-blue-600" /> Saved Inspection Mask Records
          </h3>
          <select
            value={selectedInspId}
            onChange={(e) => setSelectedInspId(e.target.value)}
            className="border border-slate-200 rounded-lg px-3 py-1.5 text-xs bg-white font-semibold"
          >
            {inspections.map((i) => (
              <option key={i.id} value={i.id}>
                INSP-#{i.id.toString().padStart(4, '0')} — {i.bridge_name} ({i.crack_count} cracks)
              </option>
            ))}
          </select>
        </div>

        {(annotatedUrl || maskPath) && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {annotatedUrl && (
              <div className="bg-slate-900 p-3 rounded-lg flex flex-col items-center">
                <span className="text-[11px] text-slate-300 mb-2">Saved Annotated Overlay</span>
                <img src={annotatedUrl} alt="Saved Overlay" className="max-h-64 object-contain rounded" />
              </div>
            )}
            {maskPath && (
              <div className="bg-slate-900 p-3 rounded-lg flex flex-col items-center">
                <span className="text-[11px] text-slate-300 mb-2">Saved Binary Mask</span>
                <img src={maskPath} alt="Saved Binary Mask" className="max-h-64 object-contain rounded" />
              </div>
            )}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-3">Crack ID</th>
                <th className="py-2.5 px-3">Confidence</th>
                <th className="py-2.5 px-3">Pixel Area</th>
                <th className="py-2.5 px-3">Skeleton Length</th>
                <th className="py-2.5 px-3">Est. Width</th>
                <th className="py-2.5 px-3">Contours</th>
                <th className="py-2.5 px-3">Severity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {detail?.detections?.length > 0 ? detail.detections.map((d: any) => (
                <tr key={d.id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3 font-mono font-bold text-blue-700">{d.crack_id}</td>
                  <td className="py-2.5 px-3">{d.confidence.toFixed(2)}</td>
                  <td className="py-2.5 px-3">{d.pixel_area ?? '-'} px²</td>
                  <td className="py-2.5 px-3">{d.pixel_length ?? '-'} px</td>
                  <td className="py-2.5 px-3">{d.pixel_width ?? '-'} px</td>
                  <td className="py-2.5 px-3">{d.segmentation?.contour_count ?? 0} polygon(s)</td>
                  <td className="py-2.5 px-3 font-semibold">{d.severity?.category || 'Minor'}</td>
                </tr>
              )) : (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No crack detections recorded for this inspection.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="bg-amber-50 border border-amber-200 p-3 rounded-lg text-[11px] text-amber-800 flex items-start space-x-2">
          <Info className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
          <span>Pixel measurements cannot be interpreted as physical millimetres unless camera scale calibration (mm/pixel) was supplied during capture.</span>
        </div>
      </div>
    </div>
  );
};
