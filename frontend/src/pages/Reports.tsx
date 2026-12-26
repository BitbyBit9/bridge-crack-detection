import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { InspectionReport, Inspection } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { FileText, Eye, Plus, Calendar, Download, CheckCircle, X, RefreshCw } from 'lucide-react';

export const Reports: React.FC = () => {
  const [reports, setReports] = useState<InspectionReport[]>([]);
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [selectedReport, setSelectedReport] = useState<InspectionReport | null>(null);
  const [showGenerateModal, setShowGenerateModal] = useState<boolean>(false);
  const [selectedInspId, setSelectedInspId] = useState<number>(1);
  const [reportTitle, setReportTitle] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);

  const loadData = async () => {
    try {
      const [rData, iData] = await Promise.all([api.getReports(), api.getInspections()]);
      setReports(rData || []);
      setInspections(iData || []);
      if (iData && iData.length > 0) setSelectedInspId(iData[0].id);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.generateReport(selectedInspId, reportTitle || undefined);
      setShowGenerateModal(false);
      setReportTitle('');
      loadData();
    } catch (err: any) {
      alert(err.message || 'Error generating report');
    } finally {
      setLoading(false);
    }
  };

  const handleRegenerate = async (id: number) => {
    try {
      const updated = await api.regenerateReport(id);
      if (selectedReport?.id === id) setSelectedReport(updated);
      loadData();
    } catch (err: any) {
      alert(err.message || 'Failed to regenerate report');
    }
  };

  const handleDownloadPdf = async (rpt: InspectionReport) => {
    try {
      await api.downloadReportPdf(rpt.id, `${rpt.report_number}.pdf`);
    } catch (err: any) {
      alert(err.message || 'Failed to download PDF');
    }
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Inspection Engineering Reports</h2>
          <p className="text-xs text-slate-500 mt-1">17-section structured inspection reports with HTML preview, regeneration, and binary PDF export.</p>
        </div>

        <button
          onClick={() => setShowGenerateModal(true)}
          className="inline-flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm"
        >
          <Plus className="w-4 h-4 mr-1.5" /> Generate New Report
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {reports.map((rpt) => (
          <div key={rpt.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono font-bold bg-blue-50 text-blue-700 px-2 py-0.5 rounded border border-blue-200">
                  {rpt.report_number}
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center">
                  <CheckCircle className="w-3 h-3 mr-1" /> {rpt.status}
                </span>
              </div>
              <h3 className="text-sm font-bold text-slate-800 line-clamp-1">{rpt.title}</h3>
              <p className="text-[11px] text-slate-500 line-clamp-2 leading-relaxed">
                {rpt.ai_summary || 'Comprehensive computer vision crack assessment report.'}
              </p>
              <div className="flex items-center text-[11px] text-slate-400 pt-2">
                <Calendar className="w-3.5 h-3.5 mr-1" />
                {new Date(rpt.generated_date).toLocaleDateString()}
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
              <button
                onClick={() => setSelectedReport(rpt)}
                className="text-xs font-semibold text-blue-600 hover:text-blue-800 flex items-center"
              >
                <Eye className="w-3.5 h-3.5 mr-1" /> Preview
              </button>
              <div className="flex items-center space-x-1.5">
                <button
                  onClick={() => handleRegenerate(rpt.id)}
                  className="p-1.5 text-slate-500 hover:text-blue-600 hover:bg-blue-50 rounded border border-slate-200"
                  title="Regenerate Report"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleDownloadPdf(rpt)}
                  className="px-2.5 py-1 text-[11px] font-semibold text-white bg-blue-600 hover:bg-blue-700 rounded flex items-center"
                  title="Download Binary PDF"
                >
                  <Download className="w-3.5 h-3.5 mr-1" /> PDF
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {selectedReport && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl max-w-4xl w-full h-[90vh] flex flex-col overflow-hidden">
            <div className="p-4 border-b border-slate-200 flex justify-between items-center bg-slate-50">
              <div className="flex items-center space-x-2">
                <FileText className="w-4 h-4 text-blue-600" />
                <span className="text-sm font-bold text-slate-800">{selectedReport.title}</span>
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => handleRegenerate(selectedReport.id)}
                  className="px-3 py-1.5 border border-slate-300 bg-white text-slate-700 rounded text-xs font-semibold hover:bg-slate-100 flex items-center"
                >
                  <RefreshCw className="w-3.5 h-3.5 mr-1" /> Regenerate
                </button>
                <button
                  onClick={() => handleDownloadPdf(selectedReport)}
                  className="px-3 py-1.5 bg-blue-600 text-white rounded text-xs font-semibold hover:bg-blue-700 flex items-center"
                >
                  <Download className="w-3.5 h-3.5 mr-1.5" /> Download PDF
                </button>
                <button onClick={() => setSelectedReport(null)} className="p-1 text-slate-400 hover:text-slate-600 rounded">
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="flex-1 overflow-auto bg-slate-100 p-4">
              <iframe
                src={api.getReportHtmlUrl(selectedReport.id)}
                className="w-full h-full min-h-[600px] bg-white rounded shadow-sm border border-slate-200"
                title="Report Preview"
              />
            </div>
          </div>
        </div>
      )}

      {showGenerateModal && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <h3 className="text-base font-bold text-slate-800 mb-3">Compile Inspection Report</h3>
            <form onSubmit={handleGenerate} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Target Inspection Survey *</label>
                <select
                  value={selectedInspId}
                  onChange={(e) => setSelectedInspId(parseInt(e.target.value))}
                  className="w-full p-2 border border-slate-200 rounded-lg"
                >
                  {inspections.map((i) => (
                    <option key={i.id} value={i.id}>
                      #{i.id} - {i.bridge_name} ({new Date(i.inspection_date).toLocaleDateString()}) - {i.crack_count} cracks
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Custom Title (Optional)</label>
                <input
                  placeholder="e.g. Biannual Superstructure Integrity Assessment"
                  value={reportTitle}
                  onChange={(e) => setReportTitle(e.target.value)}
                  className="w-full p-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div className="flex justify-end space-x-2 pt-2">
                <button type="button" onClick={() => setShowGenerateModal(false)} className="px-4 py-2 border border-slate-200 rounded-lg text-slate-600">
                  Cancel
                </button>
                <button type="submit" disabled={loading} className="px-4 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700">
                  {loading ? 'Synthesizing...' : 'Generate Report'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
