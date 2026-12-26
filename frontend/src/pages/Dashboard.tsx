import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { 
  Layers, 
  ClipboardCheck, 
  AlertOctagon, 
  AlertTriangle, 
  CheckCircle2, 
  ArrowUpRight, 
  Activity,
  Calendar
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell 
} from 'recharts';

export const Dashboard: React.FC<{ onNavigate: (page: string) => void }> = ({ onNavigate }) => {
  const [bridges, setBridges] = useState<any[]>([]);
  const [inspections, setInspections] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [bData, iData] = await Promise.all([
          api.getBridges(),
          api.getInspections()
        ]);
        setBridges(bData || []);
        setInspections(iData || []);
      } catch (err) {
        console.error("Dashboard data load error:", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const totalCracks = inspections.reduce((acc, curr) => acc + (curr.crack_count || 0), 0);
  const minorCount = inspections.filter(i => i.overall_severity === 'Minor').length;
  const moderateCount = inspections.filter(i => i.overall_severity === 'Moderate').length;
  const majorCount = inspections.filter(i => i.overall_severity === 'Major').length;

  const severityPieData = [
    { name: 'Minor', value: minorCount, color: '#16a34a' },
    { name: 'Moderate', value: moderateCount, color: '#d97706' },
    { name: 'Major', value: majorCount, color: '#dc2626' },
  ];

  const bridgeTrendData = bridges.slice(0, 5).map(b => ({
    name: b.name.split(' ')[0],
    inspections: b.inspection_count || 0,
  }));

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Registered Bridges</span>
            <Layers className="w-4 h-4 text-blue-600" />
          </div>
          <div className="text-2xl font-bold text-slate-800">{bridges.length}</div>
          <div className="text-[11px] text-slate-500 mt-1">Monitored structural assets</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Inspections</span>
            <ClipboardCheck className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-slate-800">{inspections.length}</div>
          <div className="text-[11px] text-slate-500 mt-1">Multi-modal surveys recorded</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Identified Cracks</span>
            <Activity className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-slate-800">{totalCracks}</div>
          <div className="text-[11px] text-slate-500 mt-1">YOLO11 detected defect instances</div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Major Defect Alerts</span>
            <AlertOctagon className="w-4 h-4 text-red-600" />
          </div>
          <div className="text-2xl font-bold text-red-600">{majorCount}</div>
          <div className="text-[11px] text-red-500 mt-1 font-medium">Require structural intervention</div>
        </div>
      </div>

      {/* Analytics Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h3 className="text-sm font-bold text-slate-800 mb-4 flex items-center justify-between">
            <span>Inspection Surveys per Bridge Asset</span>
            <span className="text-xs font-normal text-slate-500">Asset distribution</span>
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bridgeTrendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="inspections" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <h3 className="text-sm font-bold text-slate-800 mb-2">Severity Classification Breakdown</h3>
          <div className="h-48 flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={severityPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {severityPieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center pt-3 border-t border-slate-100">
            <div>
              <div className="text-xs font-bold text-emerald-600">{minorCount}</div>
              <div className="text-[10px] text-slate-500">Minor</div>
            </div>
            <div>
              <div className="text-xs font-bold text-amber-600">{moderateCount}</div>
              <div className="text-[10px] text-slate-500">Moderate</div>
            </div>
            <div>
              <div className="text-xs font-bold text-red-600">{majorCount}</div>
              <div className="text-[10px] text-slate-500">Major</div>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Inspections Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-800">Recent Inspection Log</h3>
          <button 
            onClick={() => onNavigate('inspections')}
            className="text-xs font-semibold text-blue-600 hover:text-blue-700 flex items-center"
          >
            View all <ArrowUpRight className="w-3.5 h-3.5 ml-1" />
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 font-semibold border-b border-slate-100">
              <tr>
                <th className="py-3 px-5">Bridge</th>
                <th className="py-3 px-5">Date</th>
                <th className="py-3 px-5">Inspector</th>
                <th className="py-3 px-5">Method</th>
                <th className="py-3 px-5">Cracks</th>
                <th className="py-3 px-5">Severity</th>
                <th className="py-3 px-5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {inspections.slice(0, 5).map((insp) => (
                <tr key={insp.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="py-3 px-5 font-medium text-slate-800">{insp.bridge_name || `Bridge #${insp.bridge_id}`}</td>
                  <td className="py-3 px-5 text-slate-500">{new Date(insp.inspection_date).toLocaleDateString()}</td>
                  <td className="py-3 px-5 text-slate-600">{insp.inspector_name}</td>
                  <td className="py-3 px-5 text-slate-600">{insp.method}</td>
                  <td className="py-3 px-5 font-bold text-slate-700">{insp.crack_count}</td>
                  <td className="py-3 px-5">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                      insp.overall_severity === 'Major' 
                        ? 'bg-red-50 text-red-700 border border-red-200' 
                        : insp.overall_severity === 'Moderate'
                        ? 'bg-amber-50 text-amber-700 border border-amber-200'
                        : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    }`}>
                      {insp.overall_severity}
                    </span>
                  </td>
                  <td className="py-3 px-5 text-slate-500">{insp.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

