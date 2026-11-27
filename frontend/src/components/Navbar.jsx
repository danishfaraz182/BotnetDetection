import React from 'react';
import { ShieldAlert, Database, Cpu, Activity, BrainCircuit } from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab, health }) {
  const navItems = [
    { id: 'dashboard', label: 'SOC Dashboard', icon: Activity },
    { id: 'dataset', label: 'Dataset Management', icon: Database },
    { id: 'training', label: 'Model Training', icon: Cpu },
    { id: 'detection', label: 'Traffic Detection', icon: ShieldAlert },
    { id: 'explainability', label: 'Explainable AI & Alerts', icon: BrainCircuit },
  ];

  return (
    <header className="bg-[#0f172a] border-b border-slate-800 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16">
        <div className="flex items-center space-x-3">
          <div className="bg-blue-600/20 p-2 rounded-lg border border-blue-500/30">
            <ShieldAlert className="h-6 w-6 text-blue-400" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
              BOTNET SENTRY <span className="text-xs px-2 py-0.5 rounded bg-blue-900/60 text-blue-300 font-mono border border-blue-700/50">XAI+UNCERTAINTY</span>
            </h1>
            <p className="text-xs text-slate-400">Intelligent Flow Detection & Explainable Cybersecurity</p>
          </div>
        </div>

        <nav className="flex space-x-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-blue-600/20 text-blue-400 border border-blue-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-2 text-xs">
            <span className={`h-2.5 w-2.5 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-500 animate-pulse' : 'bg-rose-500'}`} />
            <span className="text-slate-300 font-mono">
              {health?.model_trained ? `${health.active_model}` : 'Untrained'}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
