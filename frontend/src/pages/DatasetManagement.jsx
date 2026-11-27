import React, { useState, useEffect } from 'react';
import { Database, CheckCircle2, XCircle, Upload, FileText, Download, AlertCircle, HardDrive } from 'lucide-react';
import { getDatasetStats, uploadDataset } from '../services/api';

export default function DatasetManagement() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState(null);

  const fetchStats = async () => {
    try {
      const res = await getDatasetStats();
      setStats(res.data);
    } catch (err) {
      console.error("Failed to load dataset stats:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setUploading(true);
    setUploadMessage(null);
    try {
      const res = await uploadDataset(formData);
      setUploadMessage({ type: 'success', text: `Uploaded ${file.name} (${res.data.size_mb} MB) successfully!` });
      fetchStats();
    } catch (err) {
      setUploadMessage({ type: 'error', text: err.response?.data?.detail || "Upload failed." });
    } finally {
      setUploading(false);
      if (e.target) e.target.value = '';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-900/60 p-5 rounded-xl border border-slate-800">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Database className="h-5 w-5 text-blue-400" /> CTU-13 Dataset Acquisition & Repository
        </h2>
        <p className="text-sm text-slate-400 mt-1">
          Stratosphere Laboratory CTU-13 NetFlow captures (.binetflow) for realistic botnet traffic training.
        </p>
      </div>

      {/* Upload & Summary Banner */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Card */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
          <h3 className="font-semibold text-white text-sm mb-2 flex items-center gap-2">
            <Upload className="h-4 w-4 text-blue-400" /> Ingest NetFlow / CSV / Zeek Capture
          </h3>
          <p className="text-xs text-slate-400 mb-4">
            Upload any .binetflow file or authorized Zeek conn.log network metadata.
          </p>

          <label className="border-2 border-dashed border-slate-700 hover:border-blue-500/50 bg-slate-800/20 hover:bg-slate-800/40 rounded-lg p-6 flex flex-col items-center justify-center cursor-pointer transition">
            <Upload className="h-8 w-8 text-slate-400 mb-2" />
            <span className="text-sm font-medium text-slate-300">
              {uploading ? "Uploading & Verifying..." : "Select .binetflow or .csv"}
            </span>
            <span className="text-xs text-slate-500 mt-1">Max 500 MB per capture file</span>
            <input
              type="file"
              accept=".binetflow,.csv,.log"
              onChange={handleFileUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>

          {uploadMessage && (
            <div className={`mt-3 p-3 rounded-lg text-xs flex items-center gap-2 ${
              uploadMessage.type === 'success'
                ? 'bg-emerald-950/60 text-emerald-300 border border-emerald-800/40'
                : 'bg-rose-950/60 text-rose-300 border border-rose-800/40'
            }`}>
              {uploadMessage.type === 'success' ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
              <span>{uploadMessage.text}</span>
            </div>
          )}
        </div>

        {/* Dataset Summary Cards */}
        <div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between text-slate-400 text-sm">
              <span>Scenarios Available</span>
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            </div>
            <p className="text-3xl font-bold text-white mt-2 font-mono">
              {stats?.scenarios_present?.length || 0} / 13
            </p>
            <span className="text-xs text-slate-500 mt-1 block">
              Total Disk Usage: {stats?.total_size_mb || 0} MB
            </span>
          </div>

          <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between text-slate-400 text-sm">
              <span>Status for Training</span>
              <HardDrive className="h-4 w-4 text-blue-400" />
            </div>
            <p className="text-xl font-bold mt-2 font-mono flex items-center gap-2">
              {stats?.is_ready_for_training ? (
                <span className="text-emerald-400 flex items-center gap-1.5">
                  <CheckCircle2 className="h-5 w-5" /> Ready for ML
                </span>
              ) : (
                <span className="text-amber-400 flex items-center gap-1.5">
                  <AlertCircle className="h-5 w-5" /> Awaiting Scenarios
                </span>
              )}
            </p>
            <span className="text-xs text-slate-500 mt-1 block">
              Directory: {stats?.directory}
            </span>
          </div>

          <div className="sm:col-span-2 bg-slate-900/80 p-4 rounded-xl border border-slate-800 text-xs text-slate-400">
            <h4 className="font-semibold text-slate-200 mb-1 flex items-center gap-1.5">
              <FileText className="h-4 w-4 text-blue-400" /> NetFlow Label Handling Standard
            </h4>
            <p>
              In CTU-13, ground-truth labels distinguish between background traffic, benign university traffic,
              and specific botnet actions. For binary classification, all <span className="text-rose-400 font-mono">botnet</span> flows are labeled as malicious (1),
              while normal and background flows are mapped to benign (0), with original strings preserved.
            </p>
          </div>
        </div>
      </div>

      {/* Scenarios Table */}
      <div className="bg-slate-900/80 rounded-xl border border-slate-800 overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex justify-between items-center">
          <h3 className="font-semibold text-white text-sm">CTU-13 Scenario Integrity & Presence</h3>
          <span className="text-xs text-slate-400 font-mono">Stratosphere Laboratory Official Dataset</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-300">
            <thead className="bg-slate-800/40 text-xs uppercase text-slate-400 font-medium">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Malware Family</th>
                <th className="px-4 py-3">Filename</th>
                <th className="px-4 py-3">Size (MB)</th>
                <th className="px-4 py-3">Integrity</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 font-mono text-xs">
              {stats?.scenarios_present?.map((sc) => (
                <tr key={sc.scenario_id} className="hover:bg-slate-800/30 transition">
                  <td className="px-4 py-3 text-slate-400">#{sc.scenario_id}</td>
                  <td className="px-4 py-3 font-bold text-slate-200">{sc.family}</td>
                  <td className="px-4 py-3 text-blue-400">{sc.filename}</td>
                  <td className="px-4 py-3">{sc.size_mb} MB</td>
                  <td className="px-4 py-3">
                    {sc.is_valid ? (
                      <span className="text-emerald-400 flex items-center gap-1">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Valid NetFlow
                      </span>
                    ) : (
                      <span className="text-rose-400">{sc.error}</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded text-[11px] bg-emerald-950 text-emerald-400 border border-emerald-800">
                      Available on Disk
                    </span>
                  </td>
                </tr>
              ))}

              {stats?.scenarios_missing?.map((sc) => (
                <tr key={sc.scenario_id} className="hover:bg-slate-800/20 opacity-70">
                  <td className="px-4 py-3 text-slate-500">#{sc.scenario_id}</td>
                  <td className="px-4 py-3 text-slate-400">{sc.family}</td>
                  <td className="px-4 py-3 text-slate-400">{sc.filename}</td>
                  <td className="px-4 py-3 text-slate-500">~{sc.approx_size_mb} MB</td>
                  <td className="px-4 py-3 text-slate-500">Not Downloaded</td>
                  <td className="px-4 py-3">
                    <a
                      href={sc.url}
                      target="_blank"
                      rel="noreferrer"
                      className="px-2 py-0.5 rounded text-[11px] bg-slate-800 hover:bg-slate-700 text-blue-400 hover:text-blue-300 border border-slate-700 inline-flex items-center gap-1"
                    >
                      <Download className="h-3 w-3" /> Download Link
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
