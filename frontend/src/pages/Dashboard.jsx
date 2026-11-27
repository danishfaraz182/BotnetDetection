import React, { useState, useEffect } from 'react';
import { ShieldCheck, ShieldAlert, HelpCircle, AlertTriangle, Cpu, ArrowUpRight, Radio } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell, PieChart, Pie } from 'recharts';
import { getDashboardSummary } from '../services/api';

export default function Dashboard({ onNavigate }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchSummary = async () => {
    try {
      const res = await getDashboardSummary();
      setData(res.data);
    } catch (err) {
      console.error("Dashboard fetch error:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSummary();
    const interval = setInterval(fetchSummary, 5000);
    return () => clearInterval(interval);
  }, []);

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  const evalSummary = data?.evaluation_summary || {};
  const hasModel = evalSummary?.accuracy !== undefined;

  const pieData = [
    { name: 'Normal (Benign)', value: data?.normal_flows || 0, color: '#10B981' },
    { name: 'Botnet Threats', value: data?.botnet_detections || 0, color: '#EF4444' },
    { name: 'Uncertain / Review', value: data?.uncertain_predictions || 0, color: '#F59E0B' },
  ].filter(d => d.value > 0);

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center bg-slate-900/60 p-5 rounded-xl border border-slate-800">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            Security Operations Center (SOC) Command View
            <span className="flex items-center text-xs font-normal text-emerald-400 bg-emerald-950/60 border border-emerald-800/40 px-2 py-0.5 rounded-full">
              <Radio className="h-3 w-3 mr-1 animate-pulse" /> Live Telemetry
            </span>
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Real-time bidirectional NetFlow anomaly detection and uncertainty-calibrated triage.
          </p>
        </div>
        <div className="mt-4 md:mt-0 flex gap-3">
          <button
            onClick={() => onNavigate('detection')}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-medium flex items-center gap-1.5 transition shadow"
          >
            Analyze Network Flow <ArrowUpRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 shadow-sm">
          <div className="flex justify-between items-center text-slate-400 text-sm">
            <span>Total Flows</span>
            <ActivityIcon className="h-4 w-4 text-blue-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2 font-mono">
            {data?.total_flows_analyzed?.toLocaleString() || 0}
          </p>
          <span className="text-xs text-slate-500 mt-1 block">Ingested & evaluated</span>
        </div>

        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 shadow-sm">
          <div className="flex justify-between items-center text-slate-400 text-sm">
            <span>Normal Traffic</span>
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="text-2xl font-bold text-emerald-400 mt-2 font-mono">
            {data?.normal_flows?.toLocaleString() || 0}
          </p>
          <span className="text-xs text-slate-500 mt-1 block">Benign activity</span>
        </div>

        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 shadow-sm">
          <div className="flex justify-between items-center text-slate-400 text-sm">
            <span>Botnet Detections</span>
            <ShieldAlert className="h-4 w-4 text-rose-400" />
          </div>
          <p className="text-2xl font-bold text-rose-400 mt-2 font-mono">
            {data?.botnet_detections?.toLocaleString() || 0}
          </p>
          <span className="text-xs text-slate-500 mt-1 block">Confirmed malicious</span>
        </div>

        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 shadow-sm">
          <div className="flex justify-between items-center text-slate-400 text-sm">
            <span>Uncertain / Review</span>
            <HelpCircle className="h-4 w-4 text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-amber-400 mt-2 font-mono">
            {data?.uncertain_predictions?.toLocaleString() || 0}
          </p>
          <span className="text-xs text-slate-500 mt-1 block">Calibrated abstention</span>
        </div>

        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 shadow-sm">
          <div className="flex justify-between items-center text-slate-400 text-sm">
            <span>Active Alerts</span>
            <AlertTriangle className="h-4 w-4 text-orange-400" />
          </div>
          <p className="text-2xl font-bold text-orange-400 mt-2 font-mono">
            {data?.active_alerts_count || 0}
          </p>
          <span className="text-xs text-slate-500 mt-1 block">Awaiting triage</span>
        </div>
      </div>

      {/* Model Status & Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Model Metrics Card */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-800">
              <h3 className="font-semibold text-white flex items-center gap-2">
                <Cpu className="h-4 w-4 text-blue-400" /> Active Model Status
              </h3>
              <span className="px-2 py-0.5 rounded text-xs font-mono bg-blue-900/40 text-blue-300 border border-blue-700/40">
                {data?.active_model || 'Untrained'}
              </span>
            </div>

            {hasModel ? (
              <div className="grid grid-cols-2 gap-4 my-5">
                <div className="bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400">Accuracy</span>
                  <p className="text-lg font-bold text-slate-100 font-mono">
                    {(evalSummary.accuracy * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400">F1-Score</span>
                  <p className="text-lg font-bold text-slate-100 font-mono">
                    {(evalSummary.f1_score * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400">False Positive Rate</span>
                  <p className="text-lg font-bold text-emerald-400 font-mono">
                    {(evalSummary.false_positive_rate * 100).toFixed(3)}%
                  </p>
                </div>
                <div className="bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400">Inference Latency</span>
                  <p className="text-lg font-bold text-blue-400 font-mono">
                    {evalSummary.inference_time_ms_per_1k} ms/1k
                  </p>
                </div>
              </div>
            ) : (
              <div className="py-8 text-center text-slate-500 text-sm">
                No trained model loaded yet.
              </div>
            )}
          </div>

          <button
            onClick={() => onNavigate('training')}
            className="w-full py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-lg text-xs font-medium transition"
          >
            Manage Model & Retrain
          </button>
        </div>

        {/* Protocol Distribution Bar Chart */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
          <h3 className="font-semibold text-white mb-4 text-sm flex items-center justify-between">
            <span>Protocol Distribution</span>
            <span className="text-xs text-slate-500">NetFlow Protocols</span>
          </h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.protocol_distribution || []}>
                <XAxis dataKey="protocol" stroke="#64748b" fontSize={12} />
                <YAxis stroke="#64748b" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
                  itemStyle={{ color: '#f1f5f9' }}
                />
                <Bar dataKey="count" fill="#3B82F6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Threat Distribution Pie Chart */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
          <h3 className="font-semibold text-white mb-4 text-sm flex items-center justify-between">
            <span>Threat Breakdown</span>
            <span className="text-xs text-slate-500">Classification split</span>
          </h3>
          <div className="h-52 flex items-center justify-center">
            {pieData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={75}
                    paddingAngle={4}
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
                    itemStyle={{ color: '#f1f5f9' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-slate-500 text-sm">No flows classified yet.</div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Alerts Table */}
      <div className="bg-slate-900/80 rounded-xl border border-slate-800 overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex justify-between items-center">
          <h3 className="font-semibold text-white text-sm">Recent Security Alerts</h3>
          <button
            onClick={() => onNavigate('explainability')}
            className="text-xs text-blue-400 hover:text-blue-300 font-medium"
          >
            View All Alerts & SHAP Explanations &rarr;
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-300">
            <thead className="bg-slate-800/40 text-xs uppercase text-slate-400 font-medium">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Source IP</th>
                <th className="px-4 py-3">Destination IP</th>
                <th className="px-4 py-3">Proto</th>
                <th className="px-4 py-3">Risk Score</th>
                <th className="px-4 py-3">Uncertainty</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 font-mono text-xs">
              {data?.recent_alerts && data.recent_alerts.length > 0 ? (
                data.recent_alerts.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-800/30 transition">
                    <td className="px-4 py-3 text-slate-400">{new Date(a.timestamp).toLocaleTimeString()}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                        a.severity === 'CRITICAL' ? 'bg-red-950/80 text-red-400 border border-red-800' :
                        a.severity === 'HIGH' ? 'bg-rose-950/80 text-rose-400 border border-rose-800' :
                        'bg-amber-950/80 text-amber-400 border border-amber-800'
                      }`}>
                        {a.severity}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-200">{a.src_ip}</td>
                    <td className="px-4 py-3 text-slate-200">{a.dst_ip}:{a.dport}</td>
                    <td className="px-4 py-3 uppercase">{a.proto}</td>
                    <td className="px-4 py-3">
                      <span className="font-bold text-rose-400">{a.risk_score}/100</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] ${
                        a.uncertainty_status === 'CERTAIN'
                          ? 'bg-blue-900/30 text-blue-300'
                          : 'bg-amber-900/30 text-amber-300'
                      }`}>
                        {a.uncertainty_status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-400">{a.status}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="8" className="px-4 py-8 text-center text-slate-500 font-sans">
                    No active security alerts recorded.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function ActivityIcon(props) {
  return (
    <svg {...props} xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
    </svg>
  );
}
