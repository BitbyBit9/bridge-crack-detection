import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Bridge } from '../types';
import { Plus, Search, MapPin, Building, Trash2, Edit3 } from 'lucide-react';

export const Bridges: React.FC<{ onNavigate: (page: string, bridgeId?: number) => void }> = ({ onNavigate }) => {
  const [bridges, setBridges] = useState<Bridge[]>([]);
  const [search, setSearch] = useState('');
  const [selectedType, setSelectedType] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingBridge, setEditingBridge] = useState<Bridge | null>(null);
  const [formData, setFormData] = useState({
    bridge_id: '',
    name: '',
    location: '',
    bridge_type: 'Girder',
    material: 'Reinforced Concrete',
    description: '',
  });

  const loadBridges = async () => {
    try {
      const data = await api.getBridges(search, selectedType);
      setBridges(data || []);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadBridges();
  }, [search, selectedType]);

  const openCreateModal = () => {
    setEditingBridge(null);
    setFormData({
      bridge_id: '',
      name: '',
      location: '',
      bridge_type: 'Girder',
      material: 'Reinforced Concrete',
      description: '',
    });
    setShowModal(true);
  };

  const openEditModal = (bridge: Bridge) => {
    setEditingBridge(bridge);
    setFormData({
      bridge_id: bridge.bridge_id,
      name: bridge.name,
      location: bridge.location,
      bridge_type: bridge.bridge_type,
      material: bridge.material,
      description: bridge.description || '',
    });
    setShowModal(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingBridge) {
        await api.updateBridge(editingBridge.id, {
          name: formData.name,
          location: formData.location,
          bridge_type: formData.bridge_type,
          material: formData.material,
          description: formData.description,
        });
      } else {
        await api.createBridge(formData);
      }
      setShowModal(false);
      loadBridges();
    } catch (err: any) {
      alert(err.message || 'Failed to save bridge');
    }
  };

  const handleDelete = async (bridge: Bridge) => {
    if (!window.confirm(`Delete bridge "${bridge.name}" and its associated inspection records?`)) return;
    try {
      await api.deleteBridge(bridge.id);
      loadBridges();
    } catch (err: any) {
      alert(err.message || 'Failed to delete bridge');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Bridge Infrastructure Registry</h2>
          <p className="text-xs text-slate-500 mt-1">Create, edit, search, filter, and inspect registered civil bridge assets.</p>
        </div>
        <button
          onClick={openCreateModal}
          className="inline-flex items-center px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm"
        >
          <Plus className="w-4 h-4 mr-1.5" /> Register New Bridge
        </button>
      </div>

      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-4 items-center justify-between">
        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input
            type="text"
            placeholder="Search by bridge name, ID or location..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 border border-slate-200 rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
          />
        </div>
        <select
          value={selectedType}
          onChange={(e) => setSelectedType(e.target.value)}
          className="border border-slate-200 rounded-lg px-3 py-2 text-xs bg-white text-slate-700"
        >
          <option value="">All Structural Types</option>
          <option value="Girder">Girder</option>
          <option value="Arch">Arch</option>
          <option value="Cable-stayed">Cable-stayed</option>
          <option value="Truss-Composite">Truss-Composite</option>
          <option value="Suspension">Suspension</option>
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {bridges.map((bridge) => (
          <div key={bridge.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-[10px] font-mono font-bold bg-blue-50 text-blue-700 px-2 py-0.5 rounded border border-blue-200">
                  {bridge.bridge_id}
                </span>
                <h3 className="text-base font-bold text-slate-800 mt-2">{bridge.name}</h3>
              </div>
              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                bridge.highest_severity === 'Major'
                  ? 'bg-red-50 text-red-700 border border-red-200'
                  : bridge.highest_severity === 'Moderate'
                  ? 'bg-amber-50 text-amber-700 border border-amber-200'
                  : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
              }`}>
                {bridge.highest_severity === 'None' ? 'No Cracks' : `${bridge.highest_severity} Severity`}
              </span>
            </div>

            <div className="mt-4 space-y-2 text-xs text-slate-600">
              <div className="flex items-center">
                <MapPin className="w-3.5 h-3.5 mr-2 text-slate-400 flex-shrink-0" />
                <span>{bridge.location}</span>
              </div>
              <div className="flex items-center">
                <Building className="w-3.5 h-3.5 mr-2 text-slate-400 flex-shrink-0" />
                <span>{bridge.bridge_type} • {bridge.material}</span>
              </div>
            </div>

            {bridge.description && (
              <p className="mt-3 text-[11px] text-slate-500 line-clamp-2 leading-relaxed">{bridge.description}</p>
            )}

            <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between">
              <div className="text-[11px] text-slate-500">
                <span className="font-bold text-slate-700">{bridge.inspection_count || 0}</span> inspections
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => openEditModal(bridge)}
                  className="p-1.5 text-slate-500 hover:text-blue-600 hover:bg-blue-50 rounded border border-slate-200"
                  title="Edit Bridge"
                >
                  <Edit3 className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleDelete(bridge)}
                  className="p-1.5 text-slate-500 hover:text-red-600 hover:bg-red-50 rounded border border-slate-200"
                  title="Delete Bridge"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => onNavigate('historical', bridge.id)}
                  className="text-xs font-semibold text-blue-600 hover:text-blue-800 ml-2"
                >
                  History →
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {showModal && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200">
            <h3 className="text-base font-bold text-slate-800 mb-4">
              {editingBridge ? 'Edit Bridge Record' : 'Register Bridge Asset'}
            </h3>
            <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Bridge ID *</label>
                <input
                  required
                  disabled={!!editingBridge}
                  placeholder="e.g. BR-MH-PUN-05"
                  value={formData.bridge_id}
                  onChange={(e) => setFormData({ ...formData, bridge_id: e.target.value })}
                  className="w-full p-2 border border-slate-200 rounded-lg disabled:bg-slate-100"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Bridge Name *</label>
                <input
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="w-full p-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Location *</label>
                <input
                  required
                  value={formData.location}
                  onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                  className="w-full p-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Structure Type</label>
                  <select
                    value={formData.bridge_type}
                    onChange={(e) => setFormData({ ...formData, bridge_type: e.target.value })}
                    className="w-full p-2 border border-slate-200 rounded-lg"
                  >
                    <option value="Girder">Girder</option>
                    <option value="Arch">Arch</option>
                    <option value="Cable-stayed">Cable-stayed</option>
                    <option value="Truss-Composite">Truss-Composite</option>
                    <option value="Suspension">Suspension</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Material</label>
                  <select
                    value={formData.material}
                    onChange={(e) => setFormData({ ...formData, material: e.target.value })}
                    className="w-full p-2 border border-slate-200 rounded-lg"
                  >
                    <option value="Reinforced Concrete">Reinforced Concrete</option>
                    <option value="Prestressed Concrete">Prestressed Concrete</option>
                    <option value="Steel-Composite">Steel-Composite</option>
                    <option value="Stone Masonry">Stone Masonry</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Description</label>
                <textarea
                  rows={2}
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full p-2 border border-slate-200 rounded-lg"
                />
              </div>
              <div className="flex justify-end space-x-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 border border-slate-200 rounded-lg text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700"
                >
                  Save Record
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
