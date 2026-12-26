import React from 'react';
import { useAuth } from '../context/AuthContext';
import { UserCircle, Activity, LogOut } from 'lucide-react';

interface HeaderProps {
  title: string;
}

export const Header: React.FC<HeaderProps> = ({ title }) => {
  const { user, logout } = useAuth();

  return (
    <header className="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between sticky top-0 z-10 shadow-sm">
      <div className="flex items-center space-x-3">
        <h2 className="text-lg font-bold text-slate-800">{title}</h2>
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
          <Activity className="w-3 h-3 mr-1 text-emerald-500 animate-pulse" />
          CV Engine Online
        </span>
      </div>

      <div className="flex items-center space-x-4">
        <div className="text-right">
          <div className="text-xs font-semibold text-slate-800">{user?.full_name || 'Field Engineer'}</div>
          <div className="text-[10px] text-slate-500 capitalize">{user?.role?.replace('_', ' ') || 'Inspector'}</div>
        </div>
        <div className="w-8 h-8 rounded-full bg-slate-100 border border-slate-300 flex items-center justify-center text-slate-600">
          <UserCircle className="w-5 h-5 text-blue-600" />
        </div>
        <button
          onClick={logout}
          title="Sign Out"
          className="inline-flex items-center px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:text-red-600 hover:bg-red-50 border border-slate-200 rounded-lg transition-colors"
        >
          <LogOut className="w-3.5 h-3.5 mr-1" /> Logout
        </button>
      </div>
    </header>
  );
};
