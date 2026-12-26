import React from 'react';
import { 
  LayoutDashboard, 
  Layers, 
  ClipboardCheck, 
  Image as ImageIcon, 
  Camera, 
  Video, 
  Scan, 
  History, 
  Bot, 
  FileText, 
  BarChart3, 
  Settings,
  ShieldAlert
} from 'lucide-react';

interface SidebarProps {
  currentPage: string;
  onPageChange: (page: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentPage, onPageChange }) => {
  const navItems = [
    { id: 'dashboard', label: '1. Dashboard', icon: LayoutDashboard },
    { id: 'bridges', label: '2. Bridges', icon: Layers },
    { id: 'inspections', label: '3. Inspections', icon: ClipboardCheck },
    { id: 'image-analysis', label: '4. Image Analysis', icon: ImageIcon },
    { id: 'live-detection', label: '5. Live Detection', icon: Camera, badge: 'Live' },
    { id: 'video-analysis', label: '6. Video Analysis', icon: Video },
    { id: 'segmentation', label: '7. Segmentation Results', icon: Scan },
    { id: 'historical', label: '8. Historical Analysis', icon: History },
    { id: 'ai-assistant', label: '9. AI Assistant', icon: Bot, badge: 'RAG' },
    { id: 'reports', label: '10. Reports', icon: FileText },
    { id: 'model-performance', label: '11. Model Performance', icon: BarChart3 },
    { id: 'settings', label: '12. Settings', icon: Settings },
  ];

  return (
    <aside className="w-64 bg-slate-900 text-slate-300 flex flex-col h-screen border-r border-slate-800 select-none">
      {/* Brand Header */}
      <div className="p-5 border-b border-slate-800 flex items-center space-x-3">
        <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center text-white shadow-md shadow-blue-500/20">
          <Scan className="w-5 h-5" />
        </div>
        <div>
          <h1 className="font-bold text-white text-sm leading-tight tracking-wide">BRIDGE CRACK AI</h1>
          <p className="text-[10px] text-blue-400 font-medium">B14 | PES MCOE | SPPU</p>
        </div>
      </div>

      {/* Nav List */}
      <nav className="flex-1 overflow-y-auto py-3 px-2 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentPage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onPageChange(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-medium transition-all ${
                isActive
                  ? 'bg-blue-600 text-white font-semibold shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
              }`}
            >
              <div className="flex items-center space-x-2.5">
                <Icon className={`w-4 h-4 ${isActive ? 'text-white' : 'text-slate-400'}`} />
                <span>{item.label}</span>
              </div>
              {item.badge && (
                <span className={`text-[9px] uppercase px-1.5 py-0.5 rounded font-bold ${
                  item.badge === 'Live' ? 'bg-red-500/20 text-red-400' : 'bg-blue-500/20 text-blue-300'
                }`}>
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Engineering Disclaimer Footer */}
      <div className="p-3 border-t border-slate-800/80 bg-slate-950/60 text-[10px] text-slate-400 flex items-start space-x-2">
        <ShieldAlert className="w-4 h-4 text-amber-500 flex-shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-slate-300">Engineering Assistance Tool</span>
          <p className="text-[9px] text-slate-500 mt-0.5">Automated AI assistance for preliminary inspection. Final assessment by qualified engineer.</p>
        </div>
      </div>
    </aside>
  );
};

