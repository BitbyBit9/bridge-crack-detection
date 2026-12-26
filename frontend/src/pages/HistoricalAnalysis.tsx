import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Bridge } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { TrendingUp, GitCompare } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export const HistoricalAnalysis: React.FC<{ initialBridgeId?: number }> = ({ initialBridgeId }) => {
  const [bridges, setBridges] = useState<Bridge[]>([]);
  const [selectedBridgeId, setSelectedBridgeId] = useState<number>(initialBridgeId || 1);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [inspA, setInspA] = useState<string>('');
  const [inspB, setInspB] = useState<string>('');
  const [comparison, setComparison] = useState<any | null>(null);

  useEffect(() => {
    api.getBridges()
      .then((bList) => {
        setBridges(bList || []);
        if (initialBridgeId) {
          setSelectedBridgeId(initialBridgeId);
        } else if (bList && bList.length > 0) {
          setSelectedBridgeId(bList[0].id);
        }
      })
      .catch(console.error);
  }, [initialBridgeId]);

  useEffect(() => {
    if (!selectedBridgeId) return;
    api.getBridgeHistory(selectedBridgeId)
      .then((historyData) => {
        const list = historyData.inspections || [];
        setTimeline(list);
        if (list.length >= 2) {
          setInspA(list[0].inspection_id.toString());
          setInspB(list[list.length - 1].inspection_id.toString());
        } else {
          setInspA('');
          setInspB('');
          setComparison(null);
        }
      })
      .catch(console.error);
  }, [selectedBridgeId]);

  useEffect(() => {
    if (!inspA || !inspB || inspA === inspB) {
      setComparison(null);
      return;
    }
    api.getInspectionComparison(parseInt(inspB), parseInt(inspA))
      .then(setComparison)
      .catch(console.error);
  }, [inspA, inspB]);

  const selectedBridge = bridges.find((b) => b.id === selectedBridgeId);

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Historical Bridge Defect Progression</h2>
          <p className="text-xs text-slate-500 mt-1">Inspection-level timeline comparison and defect count deltas across bridge surveys.</p>
        </div>

        <div className="flex items-center space-x-2">
          <label className="text-xs font-semibold text-slate-600">Bridge:</label>
          <select
            value={selectedBridgeId}
            onChange={(e) => setSelectedBridgeId(parseInt(e.target.value))}
            className="border border-slate-200 rounded-lg px-3 py-1.5 text-xs bg-white text-slate-700 font-semibold"
          >
            {bridges.map((b) => (
              <option key={b.id} value={b.id}>{b.name} ({b.bridge_id})</option>
            ))}
          </select>
        </div>
      </div>

      {selectedBridge && (
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <span className="text-[10px] font-mono font-bold bg-blue-50 text-blue-700 px-2 py-0.5 rounded border border-blue-200">
              {selectedBridge.bridge_id}
            </span>
            <h3 className="text-base font-bold text-slate-800 mt-1">{selectedBridge.name}</h3>
            <p className="text-xs text-slate-500 mt-0.5">{selectedBridge.location} • {selectedBridge.bridge_type}</p>
          </div>
          <div className="flex items-center space-x-6 text-xs">
            <div>
              <div className="text-[10px] text-slate-400 font-semibold uppercase">Surveys</div>
              <div className="text-base font-bold text-slate-800">{timeline.length}</div>
            </div>
            <div>
              <div className="text-[10px] text-slate-400 font-semibold uppercase">Peak Severity</div>
              <div className="text-base font-bold text-amber-600">{selectedBridge.highest_severity || 'Minor'}</div>
            </div>
          </div>
        </div>
      )}

      {timeline.length >= 2 && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
            <h3 className="text-sm font-bold text-slate-800 flex items-center">
              <GitCompare className="w-4 h-4 mr-2 text-blue-600" /> Inspection-Level Comparison
            </h3>
            <div className="flex items-center space-x-2 text-xs">
              <select value={inspA} onChange={(e) => setInspA(e.target.value)} className="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-white">
                {timeline.map((t) => (
                  <option key={t.inspection_id} value={t.inspection_id}>#{t.inspection_id} ({t.inspection_date})</option>
                ))}
              </select>
              <span className="text-slate-400 font-bold">vs</span>
              <select value={inspB} onChange={(e) => setInspB(e.target.value)} className="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-white">
                {timeline.map((t) => (
                  <option key={t.inspection_id} value={t.inspection_id}>#{t.inspection_id} ({t.inspection_date})</option>
                ))}
              </select>
            </div>
          </div>

          {comparison && comparison.earlier_inspection && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                <div className="bg-slate-50 p-4 rounded-lg border border-slate-200">
                  <div className="text-[10px] uppercase font-bold text-slate-400">Earlier Survey (#{comparison.earlier_inspection.id})</div>
                  <div className="font-bold text-slate-800 text-sm mt-1">{comparison.earlier_inspection.date}</div>
                  <div className="mt-1">Cracks: <strong>{comparison.earlier_inspection.crack_count}</strong> • {comparison.earlier_inspection.overall_severity}</div>
                </div>
                <div className="bg-slate-50 p-4 rounded-lg border border-slate-200">
                  <div className="text-[10px] uppercase font-bold text-slate-400">Later Survey (#{comparison.later_inspection.id})</div>
                  <div className="font-bold text-slate-800 text-sm mt-1">{comparison.later_inspection.date}</div>
                  <div className="mt-1">Cracks: <strong>{comparison.later_inspection.crack_count}</strong> • {comparison.later_inspection.overall_severity}</div>
                </div>
                <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
                  <div className="text-[10px] uppercase font-bold text-blue-600">Net Change</div>
                  <div className="font-bold text-blue-900 text-sm mt-1">
                    Delta: {comparison.crack_count_delta >= 0 ? `+${comparison.crack_count_delta}` : comparison.crack_count_delta} crack(s)
                  </div>
                  <div className="mt-1 text-blue-800 font-semibold">{comparison.severity_shift}</div>
                </div>
              </div>
              <p className="text-xs text-slate-600">{comparison.diff_summary}</p>
              <p className="text-[11px] text-slate-400 italic">{comparison.methodology_note}</p>
            </div>
          )}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h3 className="text-sm font-bold text-slate-800 mb-4 flex items-center">
          <TrendingUp className="w-4 h-4 mr-2 text-blue-600" /> Crack Count Trend Timeline
        </h3>
        {timeline.length > 0 ? (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={timeline}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="inspection_date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="crack_count" stroke="#2563eb" strokeWidth={3} dot={{ r: 5 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="h-48 flex items-center justify-center text-xs text-slate-400">
            No historical inspection surveys logged for this bridge.
          </div>
        )}
      </div>
    </div>
  );
};
