import React, { useState, useEffect } from 'react';
import { BrainCircuit, AlertTriangle, ShieldAlert, CheckCircle, Info, BarChart2 } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import { getEvaluation, getAlerts } from '../services/api';

export default function ExplainableAI() {
  const [evaluation, setEvaluation] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [evalRes, alertsRes] = await Promise.all([
          getEvaluation(),
          getAlerts(50)
        ]);
        setEvaluation(evalRes.data);
        setAlerts(alertsRes.data);
        if (alertsRes.data.length > 0) {
          setSelectedAlert(alertsRes.data[0]);
        }
      } catch (err) {
        console.error("Failed to load XAI & Alerts data:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const globalFeatures = evaluation?.global_feature_importance || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-900/60 p-5 rounded-xl border border-slate-800">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <BrainCircuit className="h-5 w-5 text-blue-400" /> Explainable AI (SHAP) & Security Alert Triage
        </h2>
        <p className="text-sm text-slate-400 mt-1">
          Auditable, transparent machine learning explanations for SOC analysts and incident responders.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Global SHAP Feature Importance */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
          <h3 className="font-semibold text-white text-sm mb-1 flex items-center justify-between">
            <span>Global SHAP Feature Importance</span>
            <span className="text-xs font-mono text-slate-400">TreeExplainer Mean |SHAP|</span>
          </h3>
          <p className="text-xs text-slate-400 mb-4">
            Measures which flow attributes exert the highest overall influence on botnet detection decisions.
          </p>

          <div className="h-72">
            {globalFeatures.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={globalFeatures}
                  layout="vertical"
                  margin={{ top: 5, right: 30, left: 60, bottom: 5 }}
                >
                  <XAxis type="number" stroke="#64748b" fontSize={11} />
                  <YAxis type="category" dataKey="feature" stroke="#64748b" fontSize={11} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
                    itemStyle={{ color: '#f1f5f9' }}
                    formatter={(val) => [`${val}`, 'Mean |SHAP|']}
                  />
                  <Bar dataKey="importance" fill="#3B82F6" radius={[0, 4, 4, 0]}>
                    {globalFeatures.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={index === 0 ? '#EF4444' : index < 3 ? '#F59E0B' : '#3B82F6'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-slate-500 text-sm">
                Train the model to calculate global SHAP values.
              </div>
            )}
          </div>

          <div className="mt-4 pt-3 border-t border-slate-800 grid grid-cols-2 gap-3 text-xs text-slate-400">
            <div>
              <span className="font-semibold text-slate-300 block">BytesPerPkt & BytesPerSec</span>
              <span>Captures payload size anomalies common in DDoS flooding or beaconing.</span>
            </div>
            <div>
              <span className="font-semibold text-slate-300 block">Dport & Sport</span>
              <span>Identifies unusual destination services (e.g. IRC C&C port 6667).</span>
            </div>
          </div>
        </div>

        {/* Selected Alert Details & Local SHAP */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 flex flex-col justify-between">
          <div>
            <h3 className="font-semibold text-white text-sm mb-4 pb-2 border-b border-slate-800 flex items-center justify-between">
              <span>Local Incident Explanation</span>
              {selectedAlert && (
                <span className="text-xs font-mono text-slate-400">
                  Alert #{selectedAlert.id} - {new Date(selectedAlert.timestamp).toLocaleTimeString()}
                </span>
              )}
            </h3>

            {selectedAlert ? (
              <div className="space-y-4">
                <div className="flex justify-between items-center bg-slate-800/40 p-3 rounded-lg border border-slate-700">
                  <div>
                    <span className="text-xs text-slate-400 block">Identified Threat Flow</span>
                    <span className="font-mono text-sm font-bold text-slate-200">
                      {selectedAlert.src_ip} &rarr; {selectedAlert.dst_ip}:{selectedAlert.dport}
                    </span>
                    <span className="text-xs text-slate-400 uppercase block mt-0.5">
                      Protocol: {selectedAlert.proto}
                    </span>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-slate-400 block">Risk Score</span>
                    <span className="text-xl font-bold text-rose-400 font-mono">
                      {selectedAlert.risk_score} / 100
                    </span>
                  </div>
                </div>

                {/* Local SHAP contributions */}
                <div>
                  <h4 className="text-xs font-semibold text-slate-300 mb-2">
                    Features Contributing to this Specific Alert:
                  </h4>
                  <div className="space-y-2 font-mono text-xs">
                    {selectedAlert.details?.shap_explanation?.top_features && selectedAlert.details.shap_explanation.top_features.length > 0 ? (
                      selectedAlert.details.shap_explanation.top_features.map((item, idx) => (
                        <div key={idx} className="bg-slate-800/60 p-2.5 rounded border border-slate-700/60 flex justify-between items-center">
                          <div>
                            <span className="font-semibold text-slate-200 block">{item.feature}</span>
                            <span className="text-[10px] text-slate-400 block">{item.impact}</span>
                          </div>
                          <div className="text-right">
                            <span className={`font-bold ${item.contribution > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                              {item.contribution > 0 ? `+${item.contribution}` : item.contribution}
                            </span>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="text-slate-500 text-xs py-4 text-center">
                        No local SHAP breakdown stored for this alert.
                      </div>
                    )}
                  </div>
                </div>

                <div className="bg-slate-800/30 p-3 rounded-lg border border-slate-800 text-xs">
                  <span className="text-slate-400 block mb-1">Recommended Response</span>
                  <span className="font-semibold text-slate-200">{selectedAlert.recommendation}</span>
                </div>
              </div>
            ) : (
              <div className="py-24 text-center text-slate-500 text-sm">
                Select an alert from the table below to inspect its SHAP explanation.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Security Alert Triage Table */}
      <div className="bg-slate-900/80 rounded-xl border border-slate-800 overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex justify-between items-center">
          <h3 className="font-semibold text-white text-sm flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-400" /> Persistent Security Alert Triage Queue
          </h3>
          <span className="text-xs text-slate-400 font-mono">SQLite Stored Incidents</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-300">
            <thead className="bg-slate-800/40 text-xs uppercase text-slate-400 font-medium">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Source & Destination</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Uncertainty</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 font-mono text-xs">
              {alerts.length > 0 ? (
                alerts.map((a) => (
                  <tr
                    key={a.id}
                    onClick={() => setSelectedAlert(a)}
                    className={`cursor-pointer transition ${
                      selectedAlert?.id === a.id ? 'bg-blue-900/30 border-l-2 border-blue-500' : 'hover:bg-slate-800/30'
                    }`}
                  >
                    <td className="px-4 py-3 text-slate-400">#{a.id}</td>
                    <td className="px-4 py-3 text-slate-400">{new Date(a.timestamp).toLocaleTimeString()}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                        a.severity === 'CRITICAL' ? 'bg-red-950 text-red-400 border border-red-800' :
                        a.severity === 'HIGH' ? 'bg-rose-950 text-rose-400 border border-rose-800' :
                        'bg-amber-950 text-amber-400 border border-amber-800'
                      }`}>
                        {a.severity}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-200">
                      {a.src_ip} &rarr; {a.dst_ip}:{a.dport}
                    </td>
                    <td className="px-4 py-3 font-bold text-rose-400">{a.risk_score}/100</td>
                    <td className="px-4 py-3 text-slate-300">{a.uncertainty_status}</td>
                    <td className="px-4 py-3 text-slate-400">{a.status}</td>
                    <td className="px-4 py-3">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedAlert(a);
                        }}
                        className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-blue-400 rounded text-xs"
                      >
                        Inspect SHAP
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="8" className="px-4 py-8 text-center text-slate-500 font-sans">
                    No security alerts generated yet.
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
