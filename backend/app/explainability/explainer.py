"""
Explainable AI (XAI) using SHAP (SHapley Additive exPlanations).
Computes real local flow contributions and global feature importance.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import joblib
import numpy as np
import shap


class ModelExplainer:
    """Computes SHAP explanations for tree-based and linear models."""

    def __init__(self, model: Any, feature_names: List[str], background_data: Optional[np.ndarray] = None):
        self.model = model
        self.feature_names = feature_names
        self.background_data = background_data
        self.explainer = None
        self._init_explainer()

    def _init_explainer(self):
        """Initialize appropriate SHAP explainer."""
        try:
            model_type = type(self.model).__name__
            if "Forest" in model_type or "Tree" in model_type or "XGB" in model_type:
                # TreeExplainer is fast and exact for tree ensembles
                self.explainer = shap.TreeExplainer(self.model)
            else:
                # Fallback to standard Explainer with background sample
                bg = self.background_data if self.background_data is not None else np.zeros((1, len(self.feature_names)))
                if len(bg) > 100:
                    bg = bg[:100]
                self.explainer = shap.Explainer(self.model, bg)
        except Exception as e:
            print(f"[!] Warning: SHAP explainer initialization error: {e}")
            self.explainer = None

    def get_global_importance(self, sample_data: Optional[np.ndarray] = None, max_display: int = 10) -> List[Dict[str, Any]]:
        """Calculate global feature importance across sample flows."""
        if self.explainer is None:
            return []

        data = sample_data if sample_data is not None else self.background_data
        if data is None or len(data) == 0:
            return []

        if len(data) > 150:
            data = data[:150]

        try:
            shap_values = self.explainer.shap_values(data)
            # Handle binary classifier output structure
            if isinstance(shap_values, list) and len(shap_values) > 1:
                vals = np.abs(shap_values[1]).mean(axis=0)
            elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
                vals = np.abs(shap_values[:, :, 1]).mean(axis=0)
            else:
                vals = np.abs(shap_values).mean(axis=0)

            features = []
            for name, score in zip(self.feature_names, vals):
                features.append({
                    "feature": name,
                    "importance": round(float(score), 4),
                })

            features.sort(key=lambda x: x["importance"], reverse=True)
            return features[:max_display]
        except Exception as e:
            print(f"[!] Global SHAP calculation error: {e}")
            return []

    def explain_instance(self, single_row: np.ndarray, top_n: int = 5) -> Dict[str, Any]:
        """Explain an individual prediction flow."""
        if self.explainer is None:
            return {"status": "unavailable", "top_features": []}

        try:
            row_2d = single_row.reshape(1, -1)
            shap_values = self.explainer.shap_values(row_2d)

            if isinstance(shap_values, list) and len(shap_values) > 1:
                vals = shap_values[1][0]
            elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
                vals = shap_values[0, :, 1]
            elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 2:
                vals = shap_values[0]
            else:
                vals = np.array(shap_values).flatten()

            contributions = []
            for name, val, raw_val in zip(self.feature_names, vals, row_2d[0]):
                contributions.append({
                    "feature": name,
                    "contribution": round(float(val), 4),
                    "impact": "Increases Botnet Risk" if val > 0 else "Decreases Botnet Risk",
                    "scaled_value": round(float(raw_val), 4),
                })

            # Sort by absolute contribution
            contributions.sort(key=lambda x: abs(x["contribution"]), reverse=True)

            return {
                "status": "success",
                "top_features": contributions[:top_n],
                "all_contributions": contributions,
            }
        except Exception as e:
            print(f"[!] Local SHAP explanation error: {e}")
            return {"status": "error", "error": str(e), "top_features": []}

    def save(self, filepath: Path):
        filepath.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, filepath)

    @staticmethod
    def load(filepath: Path) -> "ModelExplainer":
        return joblib.load(filepath)
