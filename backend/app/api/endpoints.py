"""
FastAPI REST API Endpoints for Botnet Detection System.
"""

from datetime import datetime
import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
import pandas as pd

from app.config import settings
from app.database.connection import get_db
from app.database.models import PredictionRecord, SecurityAlert, TrainingLog
from app.ml.engine import ml_engine
from app.schemas.flow import ExplainRequest, FlowInput, FlowPredictionResult, TrainingRequest
from app.utils.dataset_checker import check_dataset_status, CTU13_SCENARIOS

router = APIRouter()


@router.get("/health")
def get_health():
    """System health check and engine readiness."""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "model_trained": ml_engine.is_trained,
        "active_model": ml_engine.model_name if ml_engine.is_trained else "None",
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Executive SOC Dashboard Overview Metrics."""
    total_analyzed = db.query(PredictionRecord).count()
    botnet_count = db.query(PredictionRecord).filter(PredictionRecord.prediction == "BOTNET").count()
    benign_count = db.query(PredictionRecord).filter(PredictionRecord.prediction == "BENIGN").count()
    uncertain_count = db.query(PredictionRecord).filter(PredictionRecord.prediction.like("%UNCERTAIN%")).count()
    active_alerts = db.query(SecurityAlert).filter(SecurityAlert.status == "ACTIVE").count()

    recent_alerts = db.query(SecurityAlert).order_by(SecurityAlert.timestamp.desc()).limit(5).all()

    # Protocol breakdown
    protos = ["tcp", "udp", "icmp"]
    proto_dist = []
    for p in protos:
        c = db.query(PredictionRecord).filter(PredictionRecord.proto == p).count()
        proto_dist.append({"protocol": p.upper(), "count": c})

    return {
        "total_flows_analyzed": total_analyzed,
        "normal_flows": benign_count,
        "botnet_detections": botnet_count,
        "uncertain_predictions": uncertain_count,
        "active_alerts_count": active_alerts,
        "model_status": "Ready" if ml_engine.is_trained else "Untrained",
        "active_model": ml_engine.model_name if ml_engine.is_trained else "None",
        "recent_alerts": [a.to_dict() for a in recent_alerts],
        "protocol_distribution": proto_dist,
        "evaluation_summary": ml_engine.evaluation_results,
    }


@router.get("/dataset/statistics")
def get_dataset_statistics():
    """Inspect CTU-13 dataset availability and integrity."""
    status = check_dataset_status(settings.RAW_DATA_DIR)
    return status


@router.post("/dataset/upload")
def upload_dataset(file: UploadFile = File(...)):
    """Upload new CTU-13 NetFlow or CSV / Zeek capture file."""
    filename = Path(file.filename or "").name
    filename_lower = filename.lower()
    if not any(filename_lower.endswith(ext) for ext in [".binetflow", ".csv", ".log", ".txt"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supported formats: .binetflow, .csv, or Zeek .log"
        )

    settings.CTU13_RAW_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = settings.CTU13_RAW_DIR / filename

    try:
        file.file.seek(0)
        total_size = 0
        with open(dest_path, "wb") as f:
            while chunk := file.file.read(1024 * 1024):  # 1MB chunked stream
                f.write(chunk)
                total_size += len(chunk)

        if total_size == 0:
            if dest_path.exists():
                dest_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes)."
            )

        size_mb = total_size / (1024 * 1024)
        return {
            "status": "success",
            "filename": filename,
            "size_mb": round(size_mb, 2),
            "message": f"Successfully stored dataset file {filename}",
        }
    except HTTPException:
        raise
    except Exception as e:
        if dest_path.exists():
            try:
                dest_path.unlink()
            except Exception:
                pass
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")


@router.post("/training/start")
def start_training(req: TrainingRequest, db: Session = Depends(get_db)):
    """Trigger ML model training on authentic NetFlow dataset files."""
    train_file = settings.CTU13_RAW_DIR / req.train_scenario
    val_file = settings.CTU13_RAW_DIR / req.val_scenario if req.val_scenario else None

    if not train_file.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Training file {req.train_scenario} not found in {settings.CTU13_RAW_DIR}. Use scripts/download_ctu13.py or upload first."
        )

    try:
        metrics = ml_engine.train_models(
            train_file=train_file,
            val_file=val_file,
            algorithm=req.algorithm,
            max_rows=req.max_rows,
        )

        # Log training run in database
        log_entry = TrainingLog(
            algorithm=req.algorithm,
            train_scenario=req.train_scenario,
            val_scenario=req.val_scenario or "Split",
            accuracy=metrics.get("accuracy"),
            precision=metrics.get("precision"),
            recall=metrics.get("recall"),
            f1_score=metrics.get("f1_score"),
            false_positive_rate=metrics.get("false_positive_rate"),
            training_time_sec=metrics.get("training_time_sec"),
            metrics_json=json.dumps(metrics),
        )
        db.add(log_entry)
        db.commit()

        return {
            "status": "success",
            "message": f"Trained {req.algorithm} successfully on {req.train_scenario}",
            "metrics": metrics,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")


@router.get("/models")
def get_models():
    """List available and active models."""
    return {
        "active_model": ml_engine.model_name if ml_engine.is_trained else "None",
        "is_trained": ml_engine.is_trained,
        "supported_algorithms": [
            "Random Forest",
            "Logistic Regression",
            "Isolation Forest (Anomaly Detection)",
        ],
        "uncertainty_engine": "Calibrated Decision Boundary with Abstention",
        "explainability": "SHAP (TreeExplainer / LinearExplainer)",
    }


@router.post("/predict", response_model=FlowPredictionResult)
def predict_single_flow(flow: FlowInput, db: Session = Depends(get_db)):
    """Classify a single network flow with uncertainty scoring and SHAP explanation."""
    if not ml_engine.is_trained:
        raise HTTPException(status_code=400, detail="Model is not trained yet. Train the model first.")

    try:
        flow_dict = flow.model_dump()
        result = ml_engine.predict_flow(flow_dict)

        # Save to database
        record = PredictionRecord(
            src_ip=flow.SrcAddr,
            dst_ip=flow.DstAddr,
            src_port=flow.Sport,
            dst_port=flow.Dport,
            proto=flow.Proto.lower(),
            duration=flow.Dur,
            tot_pkts=flow.TotPkts,
            tot_bytes=flow.TotBytes,
            prediction=result["prediction"],
            probability=result["probability"],
            risk_score=result["risk_score"],
            uncertainty_status=result["uncertainty_status"],
            confidence_score=result["confidence_score"],
            is_anomaly=result["anomaly_analysis"]["is_anomalous"],
            model_name=result["model_used"],
            top_features_json=json.dumps(result["shap_explanation"].get("top_features", [])),
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        # Generate alert if botnet or uncertain
        if result["prediction"] == "BOTNET" or result["uncertainty_status"] == "UNCERTAIN":
            severity = "CRITICAL" if result["prediction"] == "BOTNET" and result["probability"] > 0.85 else "HIGH"
            if result["uncertainty_status"] == "UNCERTAIN":
                severity = "MEDIUM"

            alert = SecurityAlert(
                severity=severity,
                src_ip=flow.SrcAddr,
                dst_ip=flow.DstAddr,
                proto=flow.Proto.lower(),
                dport=flow.Dport,
                prediction=result["prediction"],
                probability=result["probability"],
                risk_score=result["risk_score"],
                uncertainty_status=result["uncertainty_status"],
                status="ACTIVE",
                recommendation=result["recommendation"],
                details_json=json.dumps(result),
            )
            db.add(alert)
            db.commit()

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@router.post("/predict/batch")
def predict_batch_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Analyze a batch of network flows from uploaded CSV or NetFlow file."""
    if not ml_engine.is_trained:
        raise HTTPException(status_code=400, detail="Model is not trained yet. Train the model first.")

    filename = Path(file.filename or "uploaded_file.csv").name
    filename_lower = filename.lower()
    if not any(filename_lower.endswith(ext) for ext in [".csv", ".binetflow", ".log", ".txt"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supported batch file formats: .csv, .binetflow, or .log"
        )

    try:
        file.file.seek(0)
        raw_bytes = file.file.read()
        if not raw_bytes or len(raw_bytes.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty. Please provide a valid CSV or NetFlow capture file."
            )

        # Detect encoding: try utf-8-sig, utf-8, latin-1
        text_sample = ""
        used_encoding = "utf-8"
        for enc in ["utf-8-sig", "utf-8", "latin-1", "cp1252"]:
            try:
                text_sample = raw_bytes[:16384].decode(enc)
                used_encoding = enc
                break
            except UnicodeDecodeError:
                continue
        else:
            used_encoding = "latin-1"
            text_sample = raw_bytes[:16384].decode("latin-1", errors="ignore")

        # Delimiter sniffing (comma, semicolon, tab)
        sep = ","
        try:
            dialect = csv.Sniffer().sniff(text_sample[:4096], delimiters=',;\t|')
            sep = dialect.delimiter
        except Exception:
            first_line = text_sample.splitlines()[0] if text_sample.splitlines() else ""
            if first_line.count(";") > first_line.count(","):
                sep = ";"
            elif first_line.count("\t") > first_line.count(","):
                sep = "\t"

        try:
            df = pd.read_csv(
                io.BytesIO(raw_bytes),
                sep=sep,
                encoding=used_encoding,
                nrows=300,
                low_memory=False,
                on_bad_lines="skip",
            )
        except pd.errors.EmptyDataError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded CSV file contains no readable data rows."
            )

        if df.empty or len(df) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded CSV file contains 0 data rows."
            )

        results = ml_engine.predict_batch(df, max_rows=300)

        # Batch insert top predictions to history safely
        try:
            for res in results[:50]:
                rec = PredictionRecord(
                    src_ip=res["src_ip"],
                    dst_ip=res["dst_ip"],
                    src_port=res.get("src_port", 0),
                    dst_port=res["dport"],
                    proto=res["proto"],
                    duration=res["dur"],
                    tot_pkts=res["tot_pkts"],
                    tot_bytes=res["tot_bytes"],
                    prediction=res["prediction"],
                    probability=res["probability"],
                    risk_score=res["risk_score"],
                    uncertainty_status=res["uncertainty_status"],
                    is_anomaly=res["is_anomaly"],
                    model_name=ml_engine.model_name,
                )
                db.add(rec)
            db.commit()
        except Exception as db_err:
            db.rollback()
            print(f"[!] Warning: Non-fatal error saving batch history to SQLite: {db_err}")

        return {
            "total_analyzed": len(results),
            "botnet_count": sum(1 for r in results if r["prediction"] == "BOTNET"),
            "benign_count": sum(1 for r in results if r["prediction"] == "BENIGN"),
            "uncertain_count": sum(1 for r in results if "UNCERTAIN" in r["prediction"]),
            "anomaly_count": sum(1 for r in results if r["is_anomaly"]),
            "flows": results,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch analysis error: {str(e)}")


@router.post("/explain")
def explain_flow(req: ExplainRequest):
    """Generate SHAP local feature importance explanation for a network flow."""
    if not ml_engine.is_trained or not ml_engine.explainer:
        raise HTTPException(status_code=400, detail="Model or SHAP explainer not available.")

    res = ml_engine.predict_flow(req.flow.model_dump())
    return {
        "prediction": res["prediction"],
        "probability": res["probability"],
        "risk_score": res["risk_score"],
        "shap_explanation": res["shap_explanation"],
    }


@router.get("/evaluation")
def get_evaluation():
    """Retrieve comprehensive model performance metrics & global feature importance."""
    if not ml_engine.is_trained:
        return {"status": "untrained", "message": "No model has been trained yet."}
    return ml_engine.evaluation_results


@router.get("/alerts")
def get_alerts(status_filter: Optional[str] = None, limit: int = 50, db: Session = Depends(get_db)):
    """Retrieve security alert queue."""
    query = db.query(SecurityAlert)
    if status_filter:
        query = query.filter(SecurityAlert.status == status_filter)
    alerts = query.order_by(SecurityAlert.timestamp.desc()).limit(limit).all()
    return [a.to_dict() for a in alerts]


@router.get("/alerts/{alert_id}")
def get_alert_detail(alert_id: int, db: Session = Depends(get_db)):
    """Get full details of a specific security alert."""
    alert = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return alert.to_dict()


@router.get("/history")
def get_history(limit: int = 50, db: Session = Depends(get_db)):
    """Retrieve flow prediction history."""
    records = db.query(PredictionRecord).order_by(PredictionRecord.timestamp.desc()).limit(limit).all()
    return [r.to_dict() for r in records]
