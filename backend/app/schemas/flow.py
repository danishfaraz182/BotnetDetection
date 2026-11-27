"""
Pydantic Schemas for Network Flow API Inputs and Responses.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FlowInput(BaseModel):
    """Input attributes of a single bidirectional NetFlow record."""
    Dur: float = Field(default=0.001, description="Flow duration in seconds")
    Proto: str = Field(default="tcp", description="Protocol: tcp, udp, icmp, etc.")
    Sport: int = Field(default=44321, description="Source port number")
    Dir: str = Field(default="->", description="Direction indicator ('->', '<->')")
    DstAddr: str = Field(default="147.32.84.165", description="Destination IP address")
    SrcAddr: str = Field(default="10.0.2.15", description="Source IP address")
    Dport: int = Field(default=80, description="Destination port number")
    State: str = Field(default="CON", description="Flow state: CON, INT, FIN, etc.")
    TotPkts: int = Field(default=5, description="Total packets in the flow")
    TotBytes: int = Field(default=512, description="Total bytes in the flow")


class FlowPredictionResult(BaseModel):
    """Detection output for a single network flow."""
    prediction: str
    probability: float
    risk_score: int
    uncertainty_status: str
    confidence_score: float
    recommendation: str
    anomaly_analysis: Dict[str, Any]
    shap_explanation: Dict[str, Any]
    model_used: str


class TrainingRequest(BaseModel):
    """Training trigger parameters."""
    algorithm: str = Field(default="Random Forest", description="Algorithm: 'Random Forest' or 'Logistic Regression'")
    train_scenario: str = Field(default="capture20110818-2.binetflow", description="CTU-13 training binetflow filename")
    val_scenario: Optional[str] = Field(default="capture20110816-2.binetflow", description="Held-out validation filename")
    max_rows: int = Field(default=30000, description="Max training rows to sample")


class ExplainRequest(BaseModel):
    """Request SHAP explanation for a specific flow."""
    flow: FlowInput
