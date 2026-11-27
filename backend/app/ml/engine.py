"""
Machine Learning Training, Evaluation, and Inference Engine.
Handles Random Forest, Logistic Regression, and Isolation Forest
using scenario-based splitting, probability calibration, and uncertainty scoring.
"""

import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    average_precision_score,
)

from app.config import settings
from app.explainability.explainer import ModelExplainer
from app.ml.uncertainty import uncertainty_engine
from app.preprocessing.pipeline import (
    NetFlowPreprocessor,
    load_ctu13_file,
    normalize_column_names,
    parse_port,
)


class MLEngine:
    """Core ML Pipeline Controller."""

    def __init__(self):
        self.preprocessor: Optional[NetFlowPreprocessor] = None
        self.supervised_model: Optional[Any] = None
        self.isolation_forest: Optional[IsolationForest] = None
        self.explainer: Optional[ModelExplainer] = None
        self.model_name: str = "Random Forest"
        self.evaluation_results: Dict[str, Any] = {}
        self.is_trained: bool = False
        self._load_saved_models_if_available()

    def _load_saved_models_if_available(self):
        """Attempt to restore previously trained artifacts."""
        prep_path = settings.SAVED_MODELS_DIR / "preprocessor.joblib"
        rf_path = settings.SAVED_MODELS_DIR / "random_forest.joblib"
        iso_path = settings.SAVED_MODELS_DIR / "isolation_forest.joblib"
        metrics_path = settings.SAVED_MODELS_DIR / "evaluation_metrics.json"

        if prep_path.exists() and rf_path.exists():
            try:
                self.preprocessor = NetFlowPreprocessor.load(prep_path)
                self.supervised_model = joblib.load(rf_path)
                self.model_name = "Random Forest"
                if iso_path.exists():
                    self.isolation_forest = joblib.load(iso_path)
                if metrics_path.exists():
                    with open(metrics_path, "r") as f:
                        self.evaluation_results = json.load(f)

                # Explainer
                exp_path = settings.SAVED_MODELS_DIR / "explainer.joblib"
                if exp_path.exists():
                    self.explainer = ModelExplainer.load(exp_path)
                else:
                    self.explainer = ModelExplainer(
                        self.supervised_model,
                        self.preprocessor.feature_names
                    )
                self.is_trained = True
                print("[+] Pre-existing models successfully loaded from disk.")
            except Exception as e:
                print(f"[!] Note: Could not restore saved models: {e}")

    def train_models(
        self,
        train_file: Path,
        val_file: Optional[Path] = None,
        algorithm: str = "Random Forest",
        max_rows: int = 50000,
    ) -> Dict[str, Any]:
        """
        Train ML models on authentic NetFlow data with scenario-based evaluation.
        """
        print(f"[*] Loading training dataset: {train_file.name} (max_rows={max_rows})...")
        X_train_raw, y_train, y_train_orig = load_ctu13_file(train_file, max_rows=max_rows)

        # Preprocessor fit on training data only to prevent leakage
        self.preprocessor = NetFlowPreprocessor()
        X_train_scaled = self.preprocessor.fit_transform(X_train_raw)

        # Validation dataset (scenario-held-out if provided)
        if val_file and val_file.exists():
            print(f"[*] Loading held-out validation scenario: {val_file.name}...")
            X_val_raw, y_val, _ = load_ctu13_file(val_file, max_rows=max_rows)
            X_val_scaled = self.preprocessor.transform(X_val_raw)
        else:
            # Fallback to train-test split
            from sklearn.model_selection import train_test_split
            X_train_scaled, X_val_scaled, y_train, y_val = train_test_split(
                X_train_scaled, y_train, test_size=0.25, random_state=42, stratify=y_train
            )

        print(f"[*] Training dataset shape: {X_train_scaled.shape}, Validation shape: {X_val_scaled.shape}")
        print(f"[*] Class balance - Train Botnet: {y_train.sum()} / {len(y_train)} ({y_train.mean()*100:.2f}%)")

        # 1. Supervised Model Training
        t0 = time.time()
        if algorithm == "Logistic Regression":
            model = LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")
            self.model_name = "Logistic Regression"
        else:
            # Default to robust Random Forest
            model = RandomForestClassifier(
                n_estimators=100,
                max_depth=12,
                random_state=42,
                class_weight="balanced",
                n_jobs=-1,
            )
            self.model_name = "Random Forest"

        model.fit(X_train_scaled, y_train)
        training_time = round(time.time() - t0, 3)

        # 2. Unsupervised Anomaly Detection: Isolation Forest
        t_iso = time.time()
        # Contamination estimated from training botnet ratio or conservative 0.05
        contamination = max(0.01, min(float(y_train.mean()), 0.15))
        iso_forest = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )
        # Fit on benign training instances or all training instances
        iso_forest.fit(X_train_scaled)
        self.isolation_forest = iso_forest

        # 3. Model Evaluation on Held-Out Validation Set
        t_inf_start = time.time()
        y_pred = model.predict(X_val_scaled)
        y_prob = model.predict_proba(X_val_scaled)[:, 1]
        inference_time_per_1k = round((time.time() - t_inf_start) / max(1, len(X_val_scaled)) * 1000, 4)

        cm = confusion_matrix(y_val, y_pred)
        tn, fp, fn, tp = cm.ravel() if cm.size == 4 else (0, 0, 0, 0)
        fpr = round(fp / (fp + tn), 4) if (fp + tn) > 0 else 0.0
        fnr = round(fn / (fn + tp), 4) if (fn + tp) > 0 else 0.0

        try:
            roc_auc = round(float(roc_auc_score(y_val, y_prob)), 4)
        except Exception:
            roc_auc = 0.0

        try:
            pr_auc = round(float(average_precision_score(y_val, y_prob)), 4)
        except Exception:
            pr_auc = 0.0

        metrics = {
            "algorithm": self.model_name,
            "accuracy": round(float(accuracy_score(y_val, y_pred)), 4),
            "precision": round(float(precision_score(y_val, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_val, y_pred, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_val, y_pred, zero_division=0)), 4),
            "false_positive_rate": fpr,
            "false_negative_rate": fnr,
            "roc_auc": roc_auc,
            "pr_auc": pr_auc,
            "training_time_sec": training_time,
            "inference_time_ms_per_1k": inference_time_per_1k,
            "confusion_matrix": {
                "true_negative": int(tn),
                "false_positive": int(fp),
                "false_negative": int(fn),
                "true_positive": int(tp),
            },
            "train_samples": int(len(X_train_scaled)),
            "val_samples": int(len(X_val_scaled)),
            "train_scenario": train_file.name,
            "val_scenario": val_file.name if val_file else "Stratified-Validation",
        }

        # 4. Initialize SHAP Explainer
        print("[*] Initializing SHAP Explainer on background sample...")
        background_sample = X_train_scaled[:100]
        self.explainer = ModelExplainer(
            model=model,
            feature_names=self.preprocessor.feature_names,
            background_data=background_sample,
        )

        # Global feature importance
        global_importance = self.explainer.get_global_importance(background_sample, max_display=10)
        metrics["global_feature_importance"] = global_importance

        # 5. Persist artifacts
        self.supervised_model = model
        self.evaluation_results = metrics
        self.is_trained = True

        settings.SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
        self.preprocessor.save(settings.SAVED_MODELS_DIR / "preprocessor.joblib")

        safe_name = self.model_name.lower().replace(" ", "_")
        joblib.dump(model, settings.SAVED_MODELS_DIR / f"{safe_name}.joblib")
        # Also save as default random_forest if applicable
        joblib.dump(model, settings.SAVED_MODELS_DIR / "active_model.joblib")
        joblib.dump(iso_forest, settings.SAVED_MODELS_DIR / "isolation_forest.joblib")

        if self.explainer:
            self.explainer.save(settings.SAVED_MODELS_DIR / "explainer.joblib")

        with open(settings.SAVED_MODELS_DIR / "evaluation_metrics.json", "w") as f:
            json.dump(metrics, f, indent=2)

        print(f"[+] Training completed successfully! F1-Score: {metrics['f1_score']}, FPR: {metrics['false_positive_rate']}")
        return metrics

    def predict_flow(self, flow_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze a single network flow dictionary.
        Returns prediction, probability, uncertainty status, anomaly score, and SHAP explanation.
        """
        if not self.is_trained or self.preprocessor is None or self.supervised_model is None:
            raise RuntimeError("Model is not trained yet. Please train the model first.")

        df = pd.DataFrame([flow_dict])
        scaled_features = self.preprocessor.transform(df)

        # Supervised prediction & probability
        prob = float(self.supervised_model.predict_proba(scaled_features)[0, 1])

        # Uncertainty Classification
        uncertainty_res = uncertainty_engine.evaluate(prob)

        # Unsupervised Isolation Forest Anomaly Analysis
        anomaly_score = -1.0
        is_anomaly = False
        anomaly_label = "Normal Flow Pattern"
        if self.isolation_forest:
            # isolation_forest score_samples: lower = more anomalous
            score_sample = float(self.isolation_forest.score_samples(scaled_features)[0])
            pred_iso = int(self.isolation_forest.predict(scaled_features)[0])
            is_anomaly = (pred_iso == -1)
            anomaly_score = round(float(1.0 - (score_sample + 0.5)), 3)
            if is_anomaly:
                anomaly_label = "Anomalous Traffic Pattern (Potential Novel Threat)"

        # SHAP local explanation
        explanation = {}
        if self.explainer:
            explanation = self.explainer.explain_instance(scaled_features[0], top_n=5)

        return {
            "prediction": uncertainty_res["prediction"],
            "probability": uncertainty_res["botnet_probability"],
            "risk_score": uncertainty_res["risk_score"],
            "uncertainty_status": uncertainty_res["uncertainty_status"],
            "confidence_score": uncertainty_res["confidence_score"],
            "recommendation": uncertainty_res["recommendation"],
            "anomaly_analysis": {
                "is_anomalous": is_anomaly,
                "anomaly_score": anomaly_score,
                "description": anomaly_label,
            },
            "shap_explanation": explanation,
            "model_used": self.model_name,
        }

    def predict_batch(self, df: pd.DataFrame, max_rows: int = 500) -> List[Dict[str, Any]]:
        """Batch predict on network flows DataFrame with flexible schema normalization and NaN safety."""
        if not self.is_trained or self.preprocessor is None or self.supervised_model is None:
            raise RuntimeError("Model is not trained yet. Please train the model first.")

        df_subset = df.head(max_rows).copy()
        df_subset = normalize_column_names(df_subset)
        scaled = self.preprocessor.transform(df_subset)
        probs = self.supervised_model.predict_proba(scaled)[:, 1]

        iso_preds = self.isolation_forest.predict(scaled) if self.isolation_forest else [1] * len(df_subset)

        results = []
        for i, (prob, iso_p) in enumerate(zip(probs, iso_preds)):
            u_res = uncertainty_engine.evaluate(float(prob))
            row_dict = df_subset.iloc[i].to_dict()

            # Safe string extraction
            src_ip = str(row_dict.get("SrcAddr") or "0.0.0.0").strip()
            dst_ip = str(row_dict.get("DstAddr") or "0.0.0.0").strip()
            proto = str(row_dict.get("Proto") or "tcp").strip().lower()

            sport = int(parse_port(row_dict.get("Sport", 0)))
            dport = int(parse_port(row_dict.get("Dport", 0)))

            # Safe numeric conversion for float and ints (never use int(NaN or 0))
            dur_raw = pd.to_numeric(row_dict.get("Dur", 0.0), errors="coerce")
            dur = float(dur_raw) if pd.notna(dur_raw) else 0.0

            pkts_raw = pd.to_numeric(row_dict.get("TotPkts", 0), errors="coerce")
            tot_pkts = int(pkts_raw) if pd.notna(pkts_raw) else 0

            bytes_raw = pd.to_numeric(row_dict.get("TotBytes", 0), errors="coerce")
            tot_bytes = int(bytes_raw) if pd.notna(bytes_raw) else 0

            results.append({
                "flow_id": i + 1,
                "src_ip": src_ip if src_ip and src_ip != "nan" else "0.0.0.0",
                "dst_ip": dst_ip if dst_ip and dst_ip != "nan" else "0.0.0.0",
                "src_port": sport,
                "proto": proto if proto and proto != "nan" else "tcp",
                "dport": dport,
                "dur": round(dur, 6),
                "tot_pkts": tot_pkts,
                "tot_bytes": tot_bytes,
                "prediction": u_res["prediction"],
                "probability": u_res["botnet_probability"],
                "risk_score": u_res["risk_score"],
                "uncertainty_status": u_res["uncertainty_status"],
                "is_anomaly": bool(iso_p == -1),
            })

        return results


# Global ML Engine instance
ml_engine = MLEngine()
