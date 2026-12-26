import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Scan, Lock, Mail, User, ShieldCheck, AlertCircle } from 'lucide-react';

export const Login: React.FC = () => {
  const { login, register, isLoading } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState<string>('engineer@bridgeinspect.ai');
  const [password, setPassword] = useState<string>('Admin@1234');
  const [fullName, setFullName] = useState<string>('');
  const [role, setRole] = useState<string>('engineer');
  const [error, setError] = useState<string>('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      if (mode === 'login') {
        await login(email, password);
      } else {
        await register(email, password, fullName, role);
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-lg border border-slate-200 overflow-hidden">
        <div className="bg-slate-900 px-6 py-6 text-white flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center">
            <Scan className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-wide">BRIDGE CRACK AI</h1>
            <p className="text-xs text-blue-300">Group B14 • PES Modern College of Engineering (SPPU)</p>
          </div>
        </div>

        <div className="p-6 space-y-5">
          <div className="flex bg-slate-100 p-1 rounded-lg text-xs font-semibold">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`flex-1 py-2 rounded-md transition-all ${mode === 'login' ? 'bg-white text-blue-700 shadow-sm' : 'text-slate-500'}`}
            >
              Engineer Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); }}
              className={`flex-1 py-2 rounded-md transition-all ${mode === 'register' ? 'bg-white text-blue-700 shadow-sm' : 'text-slate-500'}`}
            >
              Register Account
            </button>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-3 py-2.5 rounded-lg text-xs flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4 text-xs">
            {mode === 'register' && (
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Full Name</label>
                <div className="relative">
                  <User className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
                  <input
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Yash Bade"
                    className="w-full pl-9 pr-3 py-2 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
                <input
                  required
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="engineer@bridgeinspect.ai"
                  className="w-full pl-9 pr-3 py-2 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
                <input
                  required
                  type="password"
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="w-full pl-9 pr-3 py-2 border border-slate-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>
            </div>

            {mode === 'register' && (
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Engineering Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full p-2 border border-slate-200 rounded-lg bg-white"
                >
                  <option value="engineer">Structural Engineer</option>
                  <option value="inspector">Field Inspector</option>
                  <option value="lead_engineer">Lead Engineer</option>
                </select>
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-400 text-white font-bold rounded-lg shadow-sm transition-colors flex items-center justify-center space-x-2"
            >
              <ShieldCheck className="w-4 h-4" />
              <span>{isLoading ? 'Authenticating...' : (mode === 'login' ? 'Sign In to Dashboard' : 'Create Engineer Account')}</span>
            </button>
          </form>

          {mode === 'login' && (
            <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 text-[11px] text-slate-600 flex items-center justify-between">
              <div>
                <div className="font-semibold text-slate-700">Seeded Engineer Account</div>
                <div className="font-mono text-[10px]">engineer@bridgeinspect.ai / Admin@1234</div>
              </div>
              <button
                type="button"
                onClick={() => {
                  setEmail('engineer@bridgeinspect.ai');
                  setPassword('Admin@1234');
                }}
                className="px-2.5 py-1 bg-white border border-slate-300 rounded text-[10px] font-semibold hover:bg-slate-100"
              >
                Fill
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
