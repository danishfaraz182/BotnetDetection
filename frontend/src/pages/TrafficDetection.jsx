import React, { useState } from 'react';
import { ShieldAlert, ShieldCheck, HelpCircle, AlertTriangle, ArrowRight, Upload, Filter } from 'lucide-react';
import { predictFlow, predictBatch } from '../services/api';

export default function TrafficDetection() {
  const [activeMode, setActiveMode] = useState('single'); // 'single' or 'batch'

  // Single flow state
  const [flow, setFlow] = useState({
    Dur: 0.005,
    Proto: 'tcp',
    Sport: 45123,
    Dir: '->',
    DstAddr: '147.32.84.165',
    SrcAddr: '10.0.2.15',
    Dport: 6667,
    State: 'CON',
    TotPkts: 12,
    TotBytes: 1024,
  });
  const [singleResult, setSingleResult] = useState(null);
  const [loadingSingle, setLoadingSingle] = useState(false);

  // Batch state
  const [batchResults, setBatchResults] = useState(null);
  const [loadingBatch, setLoadingBatch] = useState(false);
  const [filterType, setFilterType] = useState('ALL');

  const handlePredictSingle = async (e) => {
    e.preventDefault();
    setLoadingSingle(true);
    try {
      const res = await predictFlow(flow);
      setSingleResult(res.data);
    } catch (err) {
      alert(err.response?.data?.detail || "Prediction error. Ensure model is trained.");
    } finally {
      setLoadingSingle(false);
    }
  };

  const handleBatchUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setLoadingBatch(true);
    try {
      const res = await predictBatch(formData);
      setBatchResults(res.data);
    } catch (err) {
      alert(err.response?.data?.detail || "Batch prediction failed. Please ensure the CSV contains flow records.");
    } finally {
      setLoadingBatch(false);
      if (e.target) e.target.value = '';
    }
  };

  const setPreset = (type) => {
    if (type === 'botnet') {
      setFlow({
        Dur: 0.0001,
        Proto: 'icmp',
        Sport: 0,
        Dir: '->',
        DstAddr: '147.32.84.165',
        SrcAddr: '10.0.2.15',
        Dport: 0,
        State: 'INT',
        TotPkts: 1,
        TotBytes: 1066,
      });
    } else if (type === 'normal') {
      setFlow({
        Dur: 1.45,
        Proto: 'tcp',
        Sport: 52140,
        Dir: '<->',
        DstAddr: '173.194.39.225',
        SrcAddr: '10.0.2.15',
        Dport: 443,
        State: 'CON',
        TotPkts: 24,
        TotBytes: 8940,
      });
    } else if (type === 'uncertain') {
      setFlow({
        Dur: 0.08,
        Proto: 'udp',
        Sport: 5353,
        Dir: '->',
        DstAddr: '224.0.0.251',
        SrcAddr: '10.0.2.15',
        Dport: 5353,
        State: 'INT',
        TotPkts: 2,
        TotBytes: 140,
      });
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-900/60 p-5 rounded-xl border border-slate-800 flex flex-col md:flex-row justify-between items-start md:items-center">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-blue-400" /> Network Flow Traffic Detection Engine
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Analyze network communications using machine learning, uncertainty bounds, and SHAP explainability.
          </p>
        </div>
        <div className="flex bg-slate-800 p-1 rounded-lg border border-slate-700 mt-4 md:mt-0">
          <button
            onClick={() => setActiveMode('single')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
              activeMode === 'single' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Single Flow Analysis
          </button>
          <button
            onClick={() => setActiveMode('batch')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
              activeMode === 'batch' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Batch Capture File
          </button>
        </div>
      </div>

      {activeMode === 'single' ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Flow Input Form */}
          <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
            <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-800">
              <h3 className="font-semibold text-white text-sm">Flow Telemetry Parameters</h3>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setPreset('normal')}
                  className="px-2 py-1 bg-emerald-950/60 hover:bg-emerald-900/60 text-emerald-400 border border-emerald-800/40 rounded text-[11px] font-medium"
                >
                  Preset: Normal
                </button>
                <button
                  type="button"
                  onClick={() => setPreset('botnet')}
                  className="px-2 py-1 bg-rose-950/60 hover:bg-rose-900/60 text-rose-400 border border-rose-800/40 rounded text-[11px] font-medium"
                >
                  Preset: Botnet
                </button>
                <button
                  type="button"
                  onClick={() => setPreset('uncertain')}
                  className="px-2 py-1 bg-amber-950/60 hover:bg-amber-900/60 text-amber-400 border border-amber-800/40 rounded text-[11px] font-medium"
                >
                  Preset: Ambiguous
                </button>
              </div>
            </div>

            <form onSubmit={handlePredictSingle} className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Source IP Address</label>
                <input
                  type="text"
                  value={flow.SrcAddr}
                  onChange={(e) => setFlow({ ...flow, SrcAddr: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Destination IP Address</label>
                <input
                  type="text"
                  value={flow.DstAddr}
                  onChange={(e) => setFlow({ ...flow, DstAddr: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Source Port (Sport)</label>
                <input
                  type="number"
                  value={flow.Sport}
                  onChange={(e) => setFlow({ ...flow, Sport: parseInt(e.target.value) || 0 })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Destination Port (Dport)</label>
                <input
                  type="number"
                  value={flow.Dport}
                  onChange={(e) => setFlow({ ...flow, Dport: parseInt(e.target.value) || 0 })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Protocol</label>
                <select
                  value={flow.Proto}
                  onChange={(e) => setFlow({ ...flow, Proto: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono uppercase"
                >
                  <option value="tcp">TCP</option>
                  <option value="udp">UDP</option>
                  <option value="icmp">ICMP</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Direction</label>
                <select
                  value={flow.Dir}
                  onChange={(e) => setFlow({ ...flow, Dir: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                >
                  <option value="->">-&gt; (Unidirectional)</option>
                  <option value="<->">&lt;-&gt; (Bidirectional)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Duration (seconds)</label>
                <input
                  type="number"
                  step="0.0001"
                  value={flow.Dur}
                  onChange={(e) => setFlow({ ...flow, Dur: parseFloat(e.target.value) || 0.0 })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Flow State</label>
                <input
                  type="text"
                  value={flow.State}
                  onChange={(e) => setFlow({ ...flow, State: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono uppercase"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Total Packets</label>
                <input
                  type="number"
                  value={flow.TotPkts}
                  onChange={(e) => setFlow({ ...flow, TotPkts: parseInt(e.target.value) || 0 })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Total Bytes</label>
                <input
                  type="number"
                  value={flow.TotBytes}
                  onChange={(e) => setFlow({ ...flow, TotBytes: parseInt(e.target.value) || 0 })}
                  className="w-full bg-slate-800 border border-slate-700 rounded p-2 text-slate-200 font-mono"
                />
              </div>

              <div className="col-span-2 pt-2">
                <button
                  type="submit"
                  disabled={loadingSingle}
                  className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-medium flex items-center justify-center gap-2 transition"
                >
                  {loadingSingle ? "Evaluating Flow..." : "Evaluate Network Flow"}
                </button>
              </div>
            </form>
          </div>

          {/* Single Prediction Result Card */}
          <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 flex flex-col justify-between">
            <div>
              <h3 className="font-semibold text-white text-sm mb-4 pb-2 border-b border-slate-800 flex items-center justify-between">
                <span>Detection & Uncertainty Evaluation</span>
                <span className="text-xs font-mono text-slate-400">
                  {singleResult?.model_used || "Awaiting Analysis"}
                </span>
              </h3>

              {singleResult ? (
                <div className="space-y-4">
                  {/* Verdict Badge */}
                  <div className={`p-4 rounded-xl border flex items-center justify-between ${
                    singleResult.prediction === 'BOTNET'
                      ? 'bg-rose-950/40 border-rose-800 text-rose-300'
                      : singleResult.prediction === 'BENIGN'
                      ? 'bg-emerald-950/40 border-emerald-800 text-emerald-300'
                      : 'bg-amber-950/40 border-amber-800 text-amber-300'
                  }`}>
                    <div className="flex items-center gap-3">
                      {singleResult.prediction === 'BOTNET' ? (
                        <ShieldAlert className="h-8 w-8 text-rose-400" />
                      ) : singleResult.prediction === 'BENIGN' ? (
                        <ShieldCheck className="h-8 w-8 text-emerald-400" />
                      ) : (
                        <HelpCircle className="h-8 w-8 text-amber-400" />
                      )}
                      <div>
                        <span className="text-xs uppercase tracking-wider block font-semibold opacity-75">
                          Classification Result
                        </span>
                        <span className="text-xl font-bold font-mono">
                          {singleResult.prediction}
                        </span>
                      </div>
                    </div>

                    <div className="text-right">
                      <span className="text-xs uppercase tracking-wider block font-semibold opacity-75">
                        Risk Score
                      </span>
                      <span className="text-2xl font-bold font-mono">
                        {singleResult.risk_score} <span className="text-xs font-normal">/ 100</span>
                      </span>
                    </div>
                  </div>

                  {/* Detailed Indicators */}
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                      <span className="text-slate-400 block">Botnet Probability</span>
                      <span className="text-base font-bold text-slate-100 font-mono mt-0.5 block">
                        {(singleResult.probability * 100).toFixed(2)}%
                      </span>
                    </div>

                    <div className="bg-slate-800/40 p-3 rounded-lg border border-slate-800">
                      <span className="text-slate-400 block">Uncertainty Status</span>
                      <span className={`text-base font-bold font-mono mt-0.5 block ${
                        singleResult.uncertainty_status === 'CERTAIN' ? 'text-blue-400' : 'text-amber-400'
                      }`}>
                        {singleResult.uncertainty_status}
                      </span>
                    </div>
                  </div>

                  {/* Isolation Forest Anomaly Analysis */}
                  <div className="bg-slate-800/30 p-3 rounded-lg border border-slate-800">
                    <span className="text-xs text-slate-400 block mb-1">
                      Isolation Forest Anomaly Analysis
                    </span>
                    <div className="flex items-center justify-between text-xs">
                      <span className={`font-medium ${
                        singleResult.anomaly_analysis.is_anomalous ? 'text-amber-400' : 'text-emerald-400'
                      }`}>
                        {singleResult.anomaly_analysis.description}
                      </span>
                      <span className="font-mono text-slate-400">
                        Score: {singleResult.anomaly_analysis.anomaly_score}
                      </span>
                    </div>
                  </div>

                  {/* SOC Recommendation */}
                  <div className="bg-slate-800/30 p-3 rounded-lg border border-slate-800">
                    <span className="text-xs text-slate-400 block mb-1">SOC Recommended Action</span>
                    <span className="text-xs font-semibold text-slate-200">
                      {singleResult.recommendation}
                    </span>
                  </div>

                  {/* Inline Top SHAP features */}
                  {singleResult.shap_explanation?.top_features && (
                    <div className="pt-2">
                      <span className="text-xs text-slate-400 font-medium block mb-2">
                        Top Contributing SHAP Features for this Prediction:
                      </span>
                      <div className="space-y-1.5 font-mono text-xs">
                        {singleResult.shap_explanation.top_features.map((f, i) => (
                          <div key={i} className="flex justify-between items-center bg-slate-800/50 p-2 rounded">
                            <span className="text-slate-300">{f.feature}</span>
                            <span className={`font-bold ${f.contribution > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                              {f.contribution > 0 ? `+${f.contribution}` : f.contribution} ({f.impact})
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="py-20 text-center text-slate-500 text-sm">
                  Fill in flow attributes on the left and click "Evaluate Network Flow" to view uncertainty-aware detection.
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        /* Batch Ingestion & Prediction */
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800 space-y-4">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 pb-4 border-b border-slate-800">
            <div>
              <h3 className="font-semibold text-white text-sm">Batch Network Capture File Ingestion</h3>
              <p className="text-xs text-slate-400">Analyze up to 300 flows from a CSV or Zeek NetFlow export.</p>
            </div>
            <label className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-medium cursor-pointer transition flex items-center gap-1.5">
              <Upload className="h-4 w-4" />
              <span>{loadingBatch ? "Processing Batch..." : "Upload CSV / NetFlow"}</span>
              <input type="file" accept=".csv,.binetflow" onChange={handleBatchUpload} disabled={loadingBatch} className="hidden" />
            </label>
          </div>

          {batchResults ? (
            <div>
              {/* Batch Summary Badges */}
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4 text-xs font-mono">
                <div className="bg-slate-800/50 p-3 rounded-lg border border-slate-700">
                  <span className="text-slate-400 block">Total Analyzed</span>
                  <span className="text-lg font-bold text-white mt-1 block">{batchResults.total_analyzed}</span>
                </div>
                <div className="bg-emerald-950/30 p-3 rounded-lg border border-emerald-800/30">
                  <span className="text-emerald-400 block">Benign Flows</span>
                  <span className="text-lg font-bold text-emerald-400 mt-1 block">{batchResults.benign_count}</span>
                </div>
                <div className="bg-rose-950/30 p-3 rounded-lg border border-rose-800/30">
                  <span className="text-rose-400 block">Botnet Alerts</span>
                  <span className="text-lg font-bold text-rose-400 mt-1 block">{batchResults.botnet_count}</span>
                </div>
                <div className="bg-amber-950/30 p-3 rounded-lg border border-amber-800/30">
                  <span className="text-amber-400 block">Uncertain</span>
                  <span className="text-lg font-bold text-amber-400 mt-1 block">{batchResults.uncertain_count}</span>
                </div>
                <div className="bg-blue-950/30 p-3 rounded-lg border border-blue-800/30">
                  <span className="text-blue-400 block">Anomalies</span>
                  <span className="text-lg font-bold text-blue-400 mt-1 block">{batchResults.anomaly_count}</span>
                </div>
              </div>

              {/* Batch Table */}
              <div className="overflow-x-auto max-h-96 overflow-y-auto border border-slate-800 rounded-lg">
                <table className="w-full text-left text-xs font-mono text-slate-300">
                  <thead className="bg-slate-800 text-slate-400 sticky top-0">
                    <tr>
                      <th className="px-3 py-2">#</th>
                      <th className="px-3 py-2">Source IP</th>
                      <th className="px-3 py-2">Destination</th>
                      <th className="px-3 py-2">Proto</th>
                      <th className="px-3 py-2">Prediction</th>
                      <th className="px-3 py-2">Risk Score</th>
                      <th className="px-3 py-2">Uncertainty</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {batchResults.flows.map((f) => (
                      <tr key={f.flow_id} className="hover:bg-slate-800/30">
                        <td className="px-3 py-2 text-slate-500">{f.flow_id}</td>
                        <td className="px-3 py-2">{f.src_ip}</td>
                        <td className="px-3 py-2">{f.dst_ip}:{f.dport}</td>
                        <td className="px-3 py-2 uppercase">{f.proto}</td>
                        <td className="px-3 py-2">
                          <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                            f.prediction === 'BOTNET' ? 'bg-rose-950 text-rose-400 border border-rose-800' :
                            f.prediction === 'BENIGN' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' :
                            'bg-amber-950 text-amber-400 border border-amber-800'
                          }`}>
                            {f.prediction}
                          </span>
                        </td>
                        <td className="px-3 py-2 font-bold">{f.risk_score}/100</td>
                        <td className="px-3 py-2 text-slate-400">{f.uncertainty_status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="py-16 text-center text-slate-500 text-sm">
              Upload a capture file above to execute high-throughput batch detection.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
