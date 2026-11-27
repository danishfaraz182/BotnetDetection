import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import DatasetManagement from './pages/DatasetManagement';
import ModelTraining from './pages/ModelTraining';
import TrafficDetection from './pages/TrafficDetection';
import ExplainableAI from './pages/ExplainableAI';
import { getHealth } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [health, setHealth] = useState(null);

  const checkHealth = async () => {
    try {
      const res = await getHealth();
      setHealth(res.data);
    } catch (err) {
      setHealth({ status: 'offline', model_trained: false });
    }
  };

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-[#0B1120] text-slate-100 flex flex-col">
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        health={health}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activeTab === 'dashboard' && <Dashboard onNavigate={setActiveTab} />}
        {activeTab === 'dataset' && <DatasetManagement />}
        {activeTab === 'training' && <ModelTraining />}
        {activeTab === 'detection' && <TrafficDetection />}
        {activeTab === 'explainability' && <ExplainableAI />}
      </main>

      <footer className="border-t border-slate-800/80 bg-[#0B1120] py-4 text-center text-xs text-slate-500 font-mono">
        Intelligent Botnet Traffic Detection System &bull; MCA Academic Research Project &bull; Explainable & Uncertainty-Aware ML
      </footer>
    </div>
  );
}
