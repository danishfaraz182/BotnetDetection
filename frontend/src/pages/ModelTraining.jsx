import React, { useState, useEffect } from 'react';
import { Cpu, Play, CheckCircle2, AlertCircle, Clock, Zap, ShieldCheck } from 'lucide-react';
import { startTraining, getEvaluation, getDatasetStats } from '../services/api';

export default function ModelTraining() {
  const [algorithm, setAlgorithm] = useState('Random Forest');
  const [trainScenario, setTrainScenario] = useState('capture20110818-2.binetflow');
  const [valScenario, setValScenario] = useState('capture20110816-2.binetflow');
  const [maxRows, setMaxRows] = useState(30000);
  const [training, setTraining] = useState(false);
  const [statusMessage, setStatusMessage] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const [availableScenarios, setAvailableScenarios] = useState([]);

  const loadData = async () => {
    try {
      const [evalRes, statRes] = await Promise.all([
        getEvaluation(),
        getDatasetStats()
      ]);
      setEvaluation(evalRes.data);
      if (statRes.data.scenarios_present) {
        setAvailableScenarios(statRes.data.scenarios_present);
      }
    } catch (err) {
      console.error("Failed to load evaluation data:", err);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleTrain = async (e) => {
    e.preventDefault();
    setTraining(true);
    setStatusMessage(null);

    try {
      const res = await startTraining({
        algorithm,
        train_scenario: trainScenario,
        val_scenario: valScenario,
        max_rows: parseInt(maxRows),
      });
      setStatusMessage({ type: 'success', text: res.data.message });
      setEvaluation(res.data.metrics);
    } catch (err) {
      setStatusMessage({
        type: 'error',
        text: err.response?.data?.detail || "Training failed. Please check backend logs."
      });
    } finally {
      setTraining(false);
    }
  };

  const cm = evaluation?.confusion_matrix;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-900/60 p-5 rounded-xl border border-slate-800">
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Cpu className="h-5 w-5 text-blue-400" /> Machine Learning Engine Training
        </h2>
        <p className="text-sm text-slate-400 mt-1">
          Train lightweight supervised classifiers and unsupervised Isolation Forest on real CTU-13 NetFlow.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Training Configuration Form */}
        <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
          <h3 className="font-semibold text-white text-sm mb-4 pb-2 border-b border-slate-800">
            Experiment Configuration
          </h3>

          <form onSubmit={handleTrain} className="space-y-4 text-sm">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Classification Algorithm
              </label>
              <select
                value={algorithm}
                onChange={(e) => setAlgorithm(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-blue-500 font-mono text-xs"
              >
                <option value="Random Forest">Random Forest (Ensemble Trees)</option>
                <option value="Logistic Regression">Logistic Regression (L2 Regularized)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Training Dataset Scenario
              </label>
              <select
                value={trainScenario}
                onChange={(e) => setTrainScenario(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-blue-500 font-mono text-xs"
              >
                {availableScenarios.map((sc) => (
                  <option key={sc.filename} value={sc.filename}>
                    Scenario #{sc.scenario_id}: {sc.family} ({sc.filename})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Held-Out Validation Scenario (Generalization Test)
              </label>
              <select
                value={valScenario}
                onChange={(e) => setValScenario(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-blue-500 font-mono text-xs"
              >
                {availableScenarios.map((sc) => (
                  <option key={sc.filename} value={sc.filename}>
                    Scenario #{sc.scenario_id}: {sc.family} ({sc.filename})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium text-slate-300 mb-1">
                <span>Training Sample Limit</span>
                <span className="font-mono text-blue-400">{maxRows.toLocaleString()} flows</span>
              </div>
              <input
                type="range"
                min="5000"
                max="50000"
                step="5000"
                value={maxRows}
                onChange={(e) => setMaxRows(e.target.value)}
                className="w-full h-1.5 bg-slate-700 rounded-lg appearance-none cursor-pointer"
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={training}
                className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 disabled:bg-blue-800/50 text-white rounded-lg text-sm font-medium flex items-center justify-center gap-2 transition shadow"
              >
                {training ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent"></div>
                    <span>Training ML Engine & SHAP...</span>
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4 fill-white" />
                    <span>Train & Evaluate Model</span>
                  </>
                )}
              </button>
            </div>
          </form>

          {statusMessage && (
            <div className={`mt-4 p-3 rounded-lg text-xs flex items-center gap-2 ${
              statusMessage.type === 'success'
                ? 'bg-emerald-950/60 text-emerald-300 border border-emerald-800/40'
                : 'bg-rose-950/60 text-rose-300 border border-rose-800/40'
            }`}>
              {statusMessage.type === 'success' ? <CheckCircle2 className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
              <span>{statusMessage.text}</span>
            </div>
          )}
        </div>

        {/* Evaluation Metrics & Confusion Matrix */}
        <div className="lg:col-span-2 space-y-6">
          {evaluation?.accuracy !== undefined ? (
            <>
              {/* Metric Cards Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                  <span className="text-xs text-slate-400">Accuracy</span>
                  <p className="text-xl font-bold text-white font-mono mt-1">
                    {(evaluation.accuracy * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                  <span className="text-xs text-slate-400">Precision</span>
                  <p className="text-xl font-bold text-emerald-400 font-mono mt-1">
                    {(evaluation.precision * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                  <span className="text-xs text-slate-400">Recall</span>
                  <p className="text-xl font-bold text-blue-400 font-mono mt-1">
                    {(evaluation.recall * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
                  <span className="text-xs text-slate-400">F1-Score</span>
                  <p className="text-xl font-bold text-indigo-400 font-mono mt-1">
                    {(evaluation.f1_score * 100).toFixed(2)}%
                  </p>
                </div>
              </div>

              {/* Secondary Metrics */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400">False Positive Rate</span>
                  <p className="text-base font-bold text-emerald-400 font-mono mt-0.5">
                    {(evaluation.false_positive_rate * 100).toFixed(3)}%
                  </p>
                </div>
                <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400">ROC-AUC</span>
                  <p className="text-base font-bold text-slate-200 font-mono mt-0.5">
                    {evaluation.roc_auc}
                  </p>
                </div>
                <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400 flex items-center gap-1">
                    <Clock className="h-3 w-3 text-slate-400" /> Training Time
                  </span>
                  <p className="text-base font-bold text-slate-200 font-mono mt-0.5">
                    {evaluation.training_time_sec}s
                  </p>
                </div>
                <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800">
                  <span className="text-xs text-slate-400 flex items-center gap-1">
                    <Zap className="h-3 w-3 text-slate-400" /> Inference Time
                  </span>
                  <p className="text-base font-bold text-blue-400 font-mono mt-0.5">
                    {evaluation.inference_time_ms_per_1k} ms/1k
                  </p>
                </div>
              </div>

              {/* Confusion Matrix Card */}
              {cm && (
                <div className="bg-slate-900/80 p-5 rounded-xl border border-slate-800">
                  <h4 className="font-semibold text-white text-sm mb-3 flex items-center justify-between">
                    <span>Validation Confusion Matrix Heatmap</span>
                    <span className="text-xs font-mono text-slate-400">
                      Scenario Held-Out Evaluation
                    </span>
                  </h4>
                  <div className="grid grid-cols-2 gap-3 font-mono text-center">
                    <div className="bg-emerald-950/40 border border-emerald-800/40 p-4 rounded-lg">
                      <span className="text-xs text-slate-400 block mb-1">True Negatives (TN)</span>
                      <span className="text-2xl font-bold text-emerald-400">{cm.true_negative?.toLocaleString()}</span>
                      <span className="text-[10px] text-slate-500 block mt-1">Normal flows correctly allowed</span>
                    </div>

                    <div className="bg-rose-950/30 border border-rose-800/30 p-4 rounded-lg">
                      <span className="text-xs text-slate-400 block mb-1">False Positives (FP)</span>
                      <span className="text-2xl font-bold text-rose-400">{cm.false_positive?.toLocaleString()}</span>
                      <span className="text-[10px] text-slate-500 block mt-1">Normal flows falsely alerted</span>
                    </div>

                    <div className="bg-amber-950/30 border border-amber-800/30 p-4 rounded-lg">
                      <span className="text-xs text-slate-400 block mb-1">False Negatives (FN)</span>
                      <span className="text-2xl font-bold text-amber-400">{cm.false_negative?.toLocaleString()}</span>
                      <span className="text-[10px] text-slate-500 block mt-1">Botnets missed on unseen malware</span>
                    </div>

                    <div className="bg-blue-950/40 border border-blue-800/40 p-4 rounded-lg">
                      <span className="text-xs text-slate-400 block mb-1">True Positives (TP)</span>
                      <span className="text-2xl font-bold text-blue-400">{cm.true_positive?.toLocaleString()}</span>
                      <span className="text-[10px] text-slate-500 block mt-1">Botnets correctly detected</span>
                    </div>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="bg-slate-900/80 p-12 rounded-xl border border-slate-800 text-center">
              <Cpu className="h-10 w-10 text-slate-600 mx-auto mb-3" />
              <h4 className="font-semibold text-slate-300">No Model Evaluation Available</h4>
              <p className="text-xs text-slate-500 mt-1 max-w-sm mx-auto">
                Configure your training parameters on the left and click "Train & Evaluate Model" to generate real metrics.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
