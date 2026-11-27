"""
Uncertainty-Aware Prediction Module.
Implements probability thresholding, risk scoring, confidence tracking,
and SOC tier escalation/abstention policies without deceptive certainty.
"""

from typing import Any, Dict


class UncertaintyClassifier:
    """Classifies model probabilities with explicit uncertainty bounds."""

    def __init__(self, high_threshold: float = 0.75, low_threshold: float = 0.25):
        self.high_threshold = high_threshold
        self.low_threshold = low_threshold

    def evaluate(self, botnet_probability: float) -> Dict[str, Any]:
        """
        Evaluate raw predicted probability and determine uncertainty status.

        Policies:
        - prob >= high_threshold: High confidence BOTNET alert.
        - prob <= low_threshold: High confidence BENIGN traffic.
        - low_threshold < prob < high_threshold: UNCERTAIN / NEEDS REVIEW.
        """
        prob = float(np_clip(botnet_probability, 0.0, 1.0))
        risk_score = int(round(prob * 100))

        if prob >= self.high_threshold:
            prediction = "BOTNET"
            uncertainty_status = "CERTAIN"
            recommendation = "Automated Block / Quarantine Source IP"
            confidence = prob
        elif prob <= self.low_threshold:
            prediction = "BENIGN"
            uncertainty_status = "CERTAIN"
            recommendation = "Normal Traffic Permitted"
            confidence = 1.0 - prob
        else:
            prediction = "UNCERTAIN / NEEDS REVIEW"
            uncertainty_status = "UNCERTAIN"
            recommendation = "Escalate to SOC Analyst for Manual Flow Inspection"
            # Distance to the decision boundary (0.5) reflects confidence
            confidence = 1.0 - (2.0 * abs(prob - 0.5))

        return {
            "prediction": prediction,
            "botnet_probability": round(prob, 4),
            "risk_score": risk_score,
            "uncertainty_status": uncertainty_status,
            "confidence_score": round(float(confidence), 4),
            "recommendation": recommendation,
            "thresholds_used": {
                "high": self.high_threshold,
                "low": self.low_threshold,
            },
        }


def np_clip(val: float, low: float, high: float) -> float:
    return max(low, min(val, high))


# Global default instance
uncertainty_engine = UncertaintyClassifier()
