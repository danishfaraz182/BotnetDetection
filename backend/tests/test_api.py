"""
Backend API Unit and Integration Tests.
Tests health, dashboard, dataset, models, single flow prediction,
and robust batch CSV / NetFlow ingestion.
"""

import sys
import io
from pathlib import Path
import pytest
from fastapi import UploadFile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.api.endpoints import (
    get_health,
    get_dashboard_summary,
    get_dataset_statistics,
    get_models,
    predict_single_flow,
    predict_batch_file,
    upload_dataset,
    get_evaluation,
)
from app.schemas.flow import FlowInput
from app.database.connection import SessionLocal


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_health_endpoint():
    data = get_health()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "model_trained" in data


def test_dashboard_summary(db_session):
    data = get_dashboard_summary(db_session)
    assert "total_flows_analyzed" in data
    assert "botnet_detections" in data
    assert "protocol_distribution" in data


def test_dataset_statistics():
    data = get_dataset_statistics()
    assert "directory_exists" in data
    assert "scenarios_present" in data
    assert data["directory_exists"] is True


def test_models_endpoint():
    data = get_models()
    assert "supported_algorithms" in data
    assert data["is_trained"] is True


def test_predict_endpoint(db_session):
    payload = FlowInput(
        Dur=0.005,
        Proto="tcp",
        Sport=45123,
        Dir="->",
        DstAddr="147.32.84.165",
        SrcAddr="10.0.2.15",
        Dport=80,
        State="CON",
        TotPkts=6,
        TotBytes=720,
    )
    data = predict_single_flow(payload, db_session)
    assert "prediction" in data
    assert "risk_score" in data
    assert "uncertainty_status" in data
    assert "shap_explanation" in data


def test_predict_batch_ctu13_nan_and_hex(db_session):
    """Test batch CSV with missing/NaN Dport and hex Sport (previously caused ValueError: cannot convert float NaN to integer)."""
    csv_bytes = b'''StartTime,Dur,Proto,SrcAddr,Sport,Dir,DstAddr,Dport,State,sTos,dTos,TotPkts,TotBytes,SrcBytes,Label
2011/08/18 15:39:35,83.0,icmp,147.32.84.202,0x0035, <?>,65.54.89.106,,INT,0,0,10,1024,512,flow=Background
2011/08/18 15:39:36,1.25,tcp,10.0.0.1,45000,->,147.32.84.165,80,CON,0,0,5,500,250,flow=From-Botnet
'''
    uf = UploadFile(filename="ctu13_test.csv", file=io.BytesIO(csv_bytes))
    data = predict_batch_file(uf, db_session)
    assert data["total_analyzed"] == 2
    assert "botnet_count" in data
    assert len(data["flows"]) == 2


def test_predict_batch_lowercase_and_semicolon(db_session):
    """Test batch CSV with lowercase column names and semicolon delimiter."""
    csv_semi = b'''dur;proto;srcaddr;sport;dir;dstaddr;dport;state;totpkts;totbytes
0.01;tcp;10.0.0.5;8080;->;10.0.0.1;80;CON;4;320
'''
    uf = UploadFile(filename="botnet_semi.csv", file=io.BytesIO(csv_semi))
    data = predict_batch_file(uf, db_session)
    assert data["total_analyzed"] == 1
    assert data["flows"][0]["proto"] == "tcp"


def test_evaluation_endpoint():
    data = get_evaluation()
    assert "accuracy" in data
    assert "confusion_matrix" in data
