import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Inspection } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Calendar, User, Plus, FileText, ChevronRight, Filter, Eye, X, ShieldCheck } from 'lucide-react';

export const Inspections: React.FC<{ onNavigate: (page: string, bridgeId?: number) => void }> = ({ onNavigate }) => {
  const { user } = useAuth();
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [selectedSeverity, setSelectedSeverity] = useState('');
  const [detailModal, setDetailModal] = useState<any | null>(null);
  const [overrideTargetId, setOverrideTargetId] = useState<number | null>(null);
  const [overrideCategory, setOverrideCategory] = useState<string>('Moderate');
  const [overrideNotes, setOverrideNotes] = useState<string>('');

  const loadData = async () => {
    try {
      const iData = await api.getInspections(undefined, selectedSeverity || undefined);
      setInspections(iData || []);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedSeverity]);

  const openDetail = async (id: number) => {
    try {
      const data = await api.getInspection(id);
      setDetailModal(data);
      setOverrideTargetId(null);
    } catch (err: any) {
      alert(err.message || 'Failed to load inspection detail');
    }
  };

  const handleOverrideSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!overrideTargetId || !detailModal) return;
    try {
      await api.overrideSeverity(
        overrideTargetId,
        overrideCategory,
        overrideNotes,
        user?.full_name || 'Structural Engineer'
      );
      const refreshed = await api.getInspection(detailModal.id);
      setDetailModal(refreshed);
      setOverrideTargetId(null);
      setOverrideNotes('');
      loadData();
    } catch (err: any) {
      alert(err.message || 'Override failed');
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Bridge Inspection Records</h2>
          <p className="text-xs text-slate-500 mt-1">Review multi-modal surveys, crack measurements, and submit engineer severity overrides.</p>
        </div>
        <button
          onClick={() => onNavigate('image-analysis')}
          className="inline-flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm"
        >
          <Plus className="w-4 h-4 mr-1.5" /> Start Image Survey
        </button>
      </div>

      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center space-x-2 text-xs font-semibold text-slate-600">
          <Filter className="w-4 h-4 text-slate-400" />
          <span>Filter by Severity:</span>
          <select
            value={selectedSeverity}
            onChange={(e) => setSelectedSeverity(e.target.value)}
            className="border border-slate-200 rounded-lg px-3 py-1.5 text-xs bg-white text-slate-700"
          >
            <option value="">All Categories</option>
            <option value="Minor">Minor</option>
            <option value="Moderate">Moderate</option>
            <option value="Major">Major</option>
          </select>
        </div>
        <div className="text-xs text-slate-500">
          Showing <span className="font-bold text-slate-700">{inspections.length}</span> records
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm divide-y divide-slate-100 overflow-hidden">
        {inspections.map((insp) => (
          <div key={insp.id} className="p-5 hover:bg-slate-50/60 transition-colors flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex items-center space-x-3">
                <span className="text-xs font-mono font-bold text-blue-600">INSP-#{insp.id.toString().padStart(4, '0')}</span>
                <h4 className="text-sm font-bold text-slate-800">{insp.bridge_name}</h4>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                  insp.overall_severity === 'Major'
                    ? 'bg-red-50 text-red-700 border border-red-200'
                    : insp.overall_severity === 'Moderate'
                    ? 'bg-amber-50 text-amber-700 border border-amber-200'
                    : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                }`}>
                  {insp.overall_severity}
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
                <span className="flex items-center"><Calendar className="w-3.5 h-3.5 mr-1" />{new Date(insp.inspection_date).toLocaleDateString()}</span>
                <span className="flex items-center"><User className="w-3.5 h-3.5 mr-1" />{insp.inspector_name}</span>
                <span className="font-medium text-slate-600">Method: {insp.method}</span>
                <span className="font-semibold text-blue-700">{insp.crack_count} crack(s)</span>
              </div>
              {insp.summary && <p className="text-[11px] text-slate-500 line-clamp-1">{insp.summary}</p>}
            </div>

            <div className="flex items-center space-x-2 w-full md:w-auto justify-end">
              <button
                onClick={() => openDetail(insp.id)}
                className="px-3 py-1.5 border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-100 flex items-center"
              >
                <Eye className="w-3.5 h-3.5 mr-1 text-blue-600" /> Inspect & Review
              </button>
              <button
                onClick={() => onNavigate('reports')}
                className="px-3 py-1.5 border border-slate-200 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-100 flex items-center"
              >
                <FileText className="w-3.5 h-3.5 mr-1" /> Reports
              </button>
              <button
                onClick={() => onNavigate('historical', insp.bridge_id)}
                className="px-3 py-1.5 bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200 rounded-lg text-xs font-semibold flex items-center"
              >
                Trends <ChevronRight className="w-3.5 h-3.5 ml-1" />
              </button>
            </div>
          </div>
        ))}
      </div>

      {detailModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl max-w-4xl w-full max-h-[90vh] flex flex-col overflow-hidden">
            <div className="p-4 border-b border-slate-200 flex justify-between items-center bg-slate-50">
              <div>
                <h3 className="text-sm font-bold text-slate-800">
                  INSP-#{detailModal.id.toString().padStart(4, '0')} — {detailModal.bridge_name}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {detailModal.method} • {detailModal.inspector_name} • Overall: {detailModal.overall_severity}
                </p>
              </div>
              <button onClick={() => setDetailModal(null)} className="p-1 text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-5 text-xs">
              {detailModal.detections?.length > 0 ? (
                <table className="w-full text-left">
                  <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-200">
                    <tr>
                      <th className="py-2 px-3">Crack ID</th>
                      <th className="py-2 px-3">Area / Len / Width</th>
                      <th className="py-2 px-3">Severity</th>
                      <th className="py-2 px-3">Status</th>
                      <th className="py-2 px-3">Engineer Review</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {detailModal.detections.map((d: any) => (
                      <tr key={d.id}>
                        <td className="py-2.5 px-3 font-mono font-bold text-blue-700">{d.crack_id}</td>
                        <td className="py-2.5 px-3">{d.pixel_area ?? 0} px² / {d.pixel_length ?? 0} px / {d.pixel_width ?? 0} px</td>
                        <td className="py-2.5 px-3 font-bold">{d.severity?.category || 'Minor'}</td>
                        <td className="py-2.5 px-3">
                          {d.severity?.is_overridden ? (
                            <span className="text-blue-700 font-semibold">Overridden ({d.severity.reviewer_name})</span>
                          ) : (
                            <span className="text-slate-500">Automated Preliminary</span>
                          )}
                        </td>
                        <td className="py-2.5 px-3">
                          {d.severity?.id && (
                            <button
                              onClick={() => {
                                setOverrideTargetId(d.severity.id);
                                setOverrideCategory(d.severity.category);
                                setOverrideNotes(d.severity.engineer_notes || '');
                              }}
                              className="px-2.5 py-1 bg-amber-50 text-amber-800 border border-amber-200 rounded font-semibold hover:bg-amber-100"
                            >
                              Override Severity
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="text-slate-500">No individual crack detections recorded for this inspection.</p>
              )}

              {overrideTargetId && (
                <form onSubmit={handleOverrideSubmit} className="bg-amber-50 border border-amber-200 rounded-xl p-4 space-y-3">
                  <div className="font-bold text-amber-900 flex items-center">
                    <ShieldCheck className="w-4 h-4 mr-1.5" /> Engineer Severity Override
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div>
                      <label className="block font-semibold text-slate-700 mb-1">Approved Category</label>
                      <select
                        value={overrideCategory}
                        onChange={(e) => setOverrideCategory(e.target.value)}
                        className="w-full p-2 border border-slate-200 rounded-lg bg-white"
                      >
                        <option value="Minor">Minor</option>
                        <option value="Moderate">Moderate</option>
                        <option value="Major">Major</option>
                      </select>
                    </div>
                    <div className="md:col-span-2">
                      <label className="block font-semibold text-slate-700 mb-1">Engineering Rationale *</label>
                      <input
                        required
                        placeholder="Document field observation or NDT justification..."
                        value={overrideNotes}
                        onChange={(e) => setOverrideNotes(e.target.value)}
                        className="w-full p-2 border border-slate-200 rounded-lg bg-white"
                      />
                    </div>
                  </div>
                  <div className="flex justify-end space-x-2">
                    <button type="button" onClick={() => setOverrideTargetId(null)} className="px-3 py-1.5 bg-white border border-slate-300 rounded-lg">
                      Cancel
                    </button>
                    <button type="submit" className="px-3 py-1.5 bg-blue-600 text-white rounded-lg font-semibold">
                      Save Engineer Override
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
