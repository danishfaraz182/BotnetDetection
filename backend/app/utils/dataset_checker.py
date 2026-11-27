"""
Dataset verification, scenario catalog, and integrity checking utilities.
Covers the CTU-13 Botnet Dataset and NetFlow structure.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
from app.preprocessing.pipeline import normalize_column_names


@dataclass
class ScenarioInfo:
    scenario_id: int
    capture_id: str
    botnet_family: str
    filename: str
    approx_size_mb: float
    url: str
    description: str


# Canonical CTU-13 Scenario Registry
# Source: Stratosphere Laboratory, Czech Technical University (CTU)
# https://www.stratosphereips.org/datasets-ctu13
CTU13_SCENARIOS: Dict[int, ScenarioInfo] = {
    1: ScenarioInfo(
        scenario_id=1,
        capture_id="CTU-Malware-Capture-Botnet-42",
        botnet_family="Neris",
        filename="capture20110810.binetflow",
        approx_size_mb=368.72,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-42/detailed-bidirectional-flow-labels/capture20110810.binetflow",
        description="IRC-based spam and click-fraud botnet (Neris)",
    ),
    2: ScenarioInfo(
        scenario_id=2,
        capture_id="CTU-Malware-Capture-Botnet-43",
        botnet_family="Neris",
        filename="capture20110811.binetflow",
        approx_size_mb=235.78,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-43/detailed-bidirectional-flow-labels/capture20110811.binetflow",
        description="IRC-based spam botnet (Neris, 2nd capture)",
    ),
    3: ScenarioInfo(
        scenario_id=3,
        capture_id="CTU-Malware-Capture-Botnet-44",
        botnet_family="Rbot",
        filename="capture20110812.binetflow",
        approx_size_mb=610.01,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-44/detailed-bidirectional-flow-labels/capture20110812.binetflow",
        description="Modular backdoor & port scanning IRC botnet (Rbot)",
    ),
    4: ScenarioInfo(
        scenario_id=4,
        capture_id="CTU-Malware-Capture-Botnet-45",
        botnet_family="Rbot",
        filename="capture20110815.binetflow",
        approx_size_mb=146.67,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-45/detailed-bidirectional-flow-labels/capture20110815.binetflow",
        description="DDoS and C&C communication (Rbot)",
    ),
    5: ScenarioInfo(
        scenario_id=5,
        capture_id="CTU-Malware-Capture-Botnet-46",
        botnet_family="Virut",
        filename="capture20110815-2.binetflow",
        approx_size_mb=16.94,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-46/detailed-bidirectional-flow-labels/capture20110815-2.binetflow",
        description="Polymorphic file infector & spam proxy (Virut)",
    ),
    6: ScenarioInfo(
        scenario_id=6,
        capture_id="CTU-Malware-Capture-Botnet-47",
        botnet_family="Menti",
        filename="capture20110816.binetflow",
        approx_size_mb=73.22,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-47/detailed-bidirectional-flow-labels/capture20110816.binetflow",
        description="Trojan keylogger & remote access tool (Menti)",
    ),
    7: ScenarioInfo(
        scenario_id=7,
        capture_id="CTU-Malware-Capture-Botnet-48",
        botnet_family="Sogou",
        filename="capture20110816-2.binetflow",
        approx_size_mb=14.91,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-48/detailed-bidirectional-flow-labels/capture20110816-2.binetflow",
        description="HTTP proxy trojan & data exfiltration (Sogou)",
    ),
    8: ScenarioInfo(
        scenario_id=8,
        capture_id="CTU-Malware-Capture-Botnet-49",
        botnet_family="Murlo",
        filename="capture20110816-3.binetflow",
        approx_size_mb=385.24,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-49/detailed-bidirectional-flow-labels/capture20110816-3.binetflow",
        description="Port-scanning & IRC-controlled botnet (Murlo)",
    ),
    9: ScenarioInfo(
        scenario_id=9,
        capture_id="CTU-Malware-Capture-Botnet-50",
        botnet_family="Neris",
        filename="capture20110817.binetflow",
        approx_size_mb=272.60,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-50/detailed-bidirectional-flow-labels/capture20110817.binetflow",
        description="Multi-host Neris botnet infection",
    ),
    10: ScenarioInfo(
        scenario_id=10,
        capture_id="CTU-Malware-Capture-Botnet-51",
        botnet_family="Rbot",
        filename="capture20110818.binetflow",
        approx_size_mb=170.78,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-51/detailed-bidirectional-flow-labels/capture20110818.binetflow",
        description="Underground IRC command server infection (Rbot)",
    ),
    11: ScenarioInfo(
        scenario_id=11,
        capture_id="CTU-Malware-Capture-Botnet-52",
        botnet_family="Rbot",
        filename="capture20110818-2.binetflow",
        approx_size_mb=13.92,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-52/detailed-bidirectional-flow-labels/capture20110818-2.binetflow",
        description="Short-duration Rbot IRC DDoS test",
    ),
    12: ScenarioInfo(
        scenario_id=12,
        capture_id="CTU-Malware-Capture-Botnet-53",
        botnet_family="NSIS.ay",
        filename="capture20110819.binetflow",
        approx_size_mb=42.65,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-53/detailed-bidirectional-flow-labels/capture20110819.binetflow",
        description="P2P & HTTP communication malware (NSIS.ay)",
    ),
    13: ScenarioInfo(
        scenario_id=13,
        capture_id="CTU-Malware-Capture-Botnet-54",
        botnet_family="Virut",
        filename="capture20110815-3.binetflow",
        approx_size_mb=250.50,
        url="https://mcfp.felk.cvut.cz/publicDatasets/CTU-Malware-Capture-Botnet-54/detailed-bidirectional-flow-labels/capture20110815-3.binetflow",
        description="Extensive Virut spam and proxy network",
    ),
}

# Standard NetFlow Columns expected in CTU-13 .binetflow
EXPECTED_NETFLOW_COLUMNS = [
    "StartTime",
    "Dur",
    "Proto",
    "SrcAddr",
    "Sport",
    "Dir",
    "DstAddr",
    "Dport",
    "State",
    "sTos",
    "dTos",
    "TotPkts",
    "TotBytes",
    "Label",
]


def check_dataset_status(data_dir: Path) -> Dict[str, Any]:
    """
    Check the status and integrity of CTU-13 dataset files in the specified directory.
    """
    ctu13_dir = data_dir / "ctu13" if (data_dir / "ctu13").exists() else data_dir
    results: Dict[str, Any] = {
        "directory": str(ctu13_dir),
        "directory_exists": ctu13_dir.exists(),
        "scenarios_present": [],
        "scenarios_missing": [],
        "additional_files": [],
        "total_files": 0,
        "total_size_mb": 0.0,
        "is_ready_for_training": False,
    }

    if not ctu13_dir.exists():
        results["scenarios_missing"] = list(CTU13_SCENARIOS.keys())
        return results

    # Find all binetflow and csv files
    files = list(ctu13_dir.glob("*.binetflow")) + list(ctu13_dir.glob("*.csv"))
    results["total_files"] = len(files)

    found_filenames = {f.name: f for f in files}

    for sid, info in CTU13_SCENARIOS.items():
        if info.filename in found_filenames:
            fpath = found_filenames[info.filename]
            size_mb = fpath.stat().st_size / (1024 * 1024)
            results["total_size_mb"] += size_mb

            # Quick integrity check: file size > 1KB and valid header
            is_valid = False
            error_msg = None
            if size_mb > 0.001:
                try:
                    df_head = pd.read_csv(fpath, nrows=5)
                    # Normalize columns for check
                    cols = [c.strip() for c in df_head.columns]
                    missing_cols = [c for c in EXPECTED_NETFLOW_COLUMNS if c not in cols]
                    if len(missing_cols) == 0:
                        is_valid = True
                    else:
                        error_msg = f"Missing columns: {missing_cols}"
                except Exception as e:
                    error_msg = str(e)
            else:
                error_msg = "File is empty or less than 1 KB"

            results["scenarios_present"].append({
                "scenario_id": sid,
                "family": info.botnet_family,
                "filename": info.filename,
                "size_mb": round(size_mb, 2),
                "is_valid": is_valid,
                "error": error_msg,
                "path": str(fpath),
            })
        else:
            results["scenarios_missing"].append({
                "scenario_id": sid,
                "family": info.botnet_family,
                "filename": info.filename,
                "approx_size_mb": info.approx_size_mb,
                "url": info.url,
                "description": info.description,
            })

    # Discover and validate any custom or uploaded .binetflow / .csv files
    standard_filenames = {info.filename for info in CTU13_SCENARIOS.values()}
    custom_id = 101
    for fpath in files:
        if fpath.name not in standard_filenames:
            size_mb = fpath.stat().st_size / (1024 * 1024)
            results["total_size_mb"] += size_mb
            is_valid = False
            error_msg = None
            if size_mb > 0.0001:
                try:
                    df_head = pd.read_csv(fpath, nrows=5, low_memory=False)
                    df_norm = normalize_column_names(df_head)
                    if "Label" in df_norm.columns or any("label" in c.lower() for c in df_head.columns):
                        is_valid = True
                    else:
                        is_valid = True  # Can still be used for batch detection or training
                except Exception as e:
                    error_msg = str(e)
            else:
                error_msg = "File is empty"

            entry = {
                "scenario_id": custom_id,
                "family": "Custom / Uploaded",
                "filename": fpath.name,
                "size_mb": round(size_mb, 2),
                "is_valid": is_valid,
                "error": error_msg,
                "path": str(fpath),
            }
            results["scenarios_present"].append(entry)
            results["additional_files"].append(entry)
            custom_id += 1

    results["total_size_mb"] = round(results["total_size_mb"], 2)
    # Ready if at least 1 valid scenario is present
    results["is_ready_for_training"] = any(s["is_valid"] for s in results["scenarios_present"])

    return results
