"""
Modular Preprocessing Pipeline for CTU-13 NetFlow Data.
Normalizes columns, engineers flow features, handles missing values,
encodes categories, balances features, and preserves original labels.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import StandardScaler


# Canonical feature lists
NUMERICAL_FEATURES = [
    "Dur",
    "TotPkts",
    "TotBytes",
    "PktsPerSec",
    "BytesPerSec",
    "BytesPerPkt",
    "Sport",
    "Dport",
    "DportIsWellKnown",
    "DportIsEphemeral",
]

CATEGORICAL_FEATURES = [
    "Proto",
    "State",
    "Dir",
]

TOP_PROTOCOLS = ["tcp", "udp", "icmp"]
TOP_STATES = ["CON", "INT", "FIN", "RST", "URH", "REQ"]

# Flexible column synonyms for robust batch CSV and NetFlow ingestion
COLUMN_ALIASES: Dict[str, List[str]] = {
    "Dur": ["dur", "duration", "flow_duration", "flow duration", "flow_dur", "flowduration", "td"],
    "Proto": ["proto", "protocol", "prot", "pr"],
    "SrcAddr": ["srcaddr", "src_addr", "src_ip", "source_ip", "srcip", "source ip", "source", "saddr", "orig_h", "id.orig_h", "sa"],
    "Sport": ["sport", "src_port", "source_port", "source port", "srcport", "orig_p", "id.orig_p", "sp"],
    "Dir": ["dir", "direction"],
    "DstAddr": ["dstaddr", "dst_addr", "dst_ip", "destination_ip", "dest_ip", "dstip", "destination ip", "destination", "daddr", "resp_h", "id.resp_h", "da"],
    "Dport": ["dport", "dst_port", "destination_port", "dest_port", "destination port", "dstport", "resp_p", "id.resp_p", "dp"],
    "State": ["state", "flags", "flow_state", "status", "conn_state"],
    "TotPkts": ["totpkts", "tot_pkts", "total_pkts", "total_packets", "total fwd packets", "total backward packets", "packets", "pkts", "tot pkts", "orig_pkts", "pkts"],
    "TotBytes": ["totbytes", "tot_bytes", "total_bytes", "total length of fwd packets", "total length of bwd packets", "bytes", "tot bytes", "orig_bytes", "orig_ip_bytes", "octets"],
    "Label": ["label", "class", "attack", "category", "classification", "threat", "target", "flow_label", "labels"],
}


def parse_port(val: Any) -> float:
    """Safely convert ports including hex representations ('0x0050') and NaNs."""
    if pd.isna(val) or val is None or val == "":
        return 0.0
    if isinstance(val, (int, np.integer)):
        return float(val)
    if isinstance(val, (float, np.floating)):
        return float(val) if not np.isnan(val) else 0.0
    val_str = str(val).strip()
    if not val_str:
        return 0.0
    if val_str.lower().startswith("0x"):
        try:
            return float(int(val_str, 16))
        except (ValueError, TypeError):
            return 0.0
    try:
        parsed = pd.to_numeric(val_str, errors="coerce")
        return float(parsed) if pd.notna(parsed) else 0.0
    except (ValueError, TypeError):
        return 0.0


def safe_numeric_series(series: pd.Series, default: float = 0.0) -> pd.Series:
    """Safely convert a pandas Series to float numeric, handling hex strings and NaNs."""
    if series.dtype == object:
        return series.apply(parse_port)
    return pd.to_numeric(series, errors="coerce").fillna(default).astype(float)


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize arbitrary CSV column names to CTU-13 canonical feature names."""
    df = df.copy()
    raw_cols = [str(c).replace("\ufeff", "").strip().strip('"').strip("'") for c in df.columns]
    df.columns = raw_cols

    mapping = {}
    for col in df.columns:
        col_clean = col.lower().replace("_", "").replace(" ", "").replace("-", "").replace(".", "")
        matched = False
        for target, aliases in COLUMN_ALIASES.items():
            if target.lower() == col_clean:
                mapping[col] = target
                matched = True
                break
            for alias in aliases:
                alias_clean = alias.lower().replace("_", "").replace(" ", "").replace("-", "").replace(".", "")
                if alias_clean == col_clean:
                    mapping[col] = target
                    matched = True
                    break
            if matched:
                break

    if mapping:
        df = df.rename(columns=mapping)
    return df


class NetFlowPreprocessor(BaseEstimator, TransformerMixin):
    """Robust NetFlow Feature Preprocessor."""

    def __init__(self):
        self.scaler = StandardScaler()
        self.fitted = False
        self.feature_names: List[str] = []
        self.class_distribution: Dict[str, int] = {}
        self.original_label_sample: Dict[str, int] = {}

    def _clean_and_engineer(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean columns, normalize synonyms, and derive robust flow behavior features."""
        df = normalize_column_names(df)

        # Ensure all required core columns exist with sensible defaults
        if "Dur" not in df.columns:
            df["Dur"] = 0.0
        if "TotPkts" not in df.columns:
            df["TotPkts"] = 1.0
        if "TotBytes" not in df.columns:
            df["TotBytes"] = 64.0
        if "Sport" not in df.columns:
            df["Sport"] = 0.0
        if "Dport" not in df.columns:
            df["Dport"] = 0.0

        # Numeric conversions
        for col in ["Dur", "TotPkts", "TotBytes"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

        # Port numbers may contain hex (e.g. '0x0050') or NaN
        df["Sport"] = safe_numeric_series(df["Sport"], default=0.0)
        df["Dport"] = safe_numeric_series(df["Dport"], default=0.0)

        # Derived behavioural features
        dur = np.maximum(df["Dur"].values.astype(float), 0.0001)
        tot_pkts = np.maximum(df["TotPkts"].values.astype(float), 1.0)
        tot_bytes = np.maximum(df["TotBytes"].values.astype(float), 1.0)

        df["PktsPerSec"] = np.clip(tot_pkts / dur, 0, 1e7)
        df["BytesPerSec"] = np.clip(tot_bytes / dur, 0, 1e9)
        df["BytesPerPkt"] = np.clip(tot_bytes / tot_pkts, 0, 65535)

        # Port semantics
        dport = df["Dport"].values.astype(float)
        df["DportIsWellKnown"] = (dport < 1024).astype(float)
        df["DportIsEphemeral"] = (dport >= 49152).astype(float)

        # Normalize Categorical columns
        if "Proto" in df.columns:
            df["Proto"] = df["Proto"].astype(str).str.lower().str.strip()
            df["Proto"] = df["Proto"].apply(lambda x: x if x in TOP_PROTOCOLS else "other")
        else:
            df["Proto"] = "other"

        if "State" in df.columns:
            df["State"] = df["State"].astype(str).str.upper().str.strip()
            df["State"] = df["State"].apply(lambda x: x if x in TOP_STATES else "OTHER")
        else:
            df["State"] = "OTHER"

        if "Dir" in df.columns:
            df["Dir"] = df["Dir"].astype(str).str.strip().fillna("->")
        else:
            df["Dir"] = "->"

        # One-hot encode categoricals with consistent dummies
        for p in TOP_PROTOCOLS:
            df[f"Proto_{p}"] = (df["Proto"] == p).astype(float)
        df["Proto_other"] = (~df["Proto"].isin(TOP_PROTOCOLS)).astype(float)

        for s in TOP_STATES:
            df[f"State_{s}"] = (df["State"] == s).astype(float)
        df["State_OTHER"] = (~df["State"].isin(TOP_STATES)).astype(float)

        df["Dir_bi"] = df["Dir"].isin(["<->", "<>"]).astype(float)
        df["Dir_uni"] = (~df["Dir"].isin(["<->", "<>"])).astype(float)

        return df

    def _get_final_feature_columns(self) -> List[str]:
        cols = list(NUMERICAL_FEATURES)
        for p in TOP_PROTOCOLS:
            cols.append(f"Proto_{p}")
        cols.append("Proto_other")
        for s in TOP_STATES:
            cols.append(f"State_{s}")
        cols.append("State_OTHER")
        cols.extend(["Dir_bi", "Dir_uni"])
        return cols

    def fit(self, X: pd.DataFrame, y: Optional[pd.Series] = None):
        """Fit preprocessor scaler on training dataset only."""
        cleaned_df = self._clean_and_engineer(X)
        self.feature_names = self._get_final_feature_columns()

        # Ensure all columns exist
        for col in self.feature_names:
            if col not in cleaned_df.columns:
                cleaned_df[col] = 0.0

        num_data = cleaned_df[NUMERICAL_FEATURES].fillna(0).values
        # Replace inf with large finite numbers
        num_data = np.nan_to_num(num_data, nan=0.0, posinf=1e9, neginf=-1e9)
        self.scaler.fit(num_data)
        self.fitted = True
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        """Transform features into scaled numpy array ready for models."""
        if not self.fitted:
            raise RuntimeError("Preprocessor must be fitted before transforming data.")

        cleaned_df = self._clean_and_engineer(X)
        for col in self.feature_names:
            if col not in cleaned_df.columns:
                cleaned_df[col] = 0.0

        num_data = cleaned_df[NUMERICAL_FEATURES].fillna(0).values
        num_data = np.nan_to_num(num_data, nan=0.0, posinf=1e9, neginf=-1e9)
        scaled_num = self.scaler.transform(num_data)

        cat_cols = [c for c in self.feature_names if c not in NUMERICAL_FEATURES]
        cat_data = cleaned_df[cat_cols].fillna(0).values

        return np.hstack([scaled_num, cat_data])

    def fit_transform(self, X: pd.DataFrame, y: Optional[pd.Series] = None) -> np.ndarray:
        return self.fit(X, y).transform(X)

    def save(self, filepath: Path) -> None:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, filepath)

    @staticmethod
    def load(filepath: Path) -> "NetFlowPreprocessor":
        return joblib.load(filepath)


def load_ctu13_file(
    filepath: Path,
    max_rows: Optional[int] = None,
) -> Tuple[pd.DataFrame, pd.Series, pd.Series]:
    """
    Read an authentic CTU-13 .binetflow or general botnet CSV file.
    When max_rows is specified, samples evenly across the capture
    to ensure botnet attack phases are properly represented.
    Returns:
        X: features DataFrame
        y_binary: mapped binary labels (0 = BENIGN, 1 = BOTNET)
        y_original: preserved original label strings
    """
    # Auto-detect delimiter and encoding
    raw_head = b""
    with open(filepath, "rb") as f:
        raw_head = f.read(8192)

    used_encoding = "utf-8"
    for enc in ["utf-8-sig", "utf-8", "latin-1"]:
        try:
            head_sample = raw_head.decode(enc)
            used_encoding = enc
            break
        except UnicodeDecodeError:
            continue
    else:
        head_sample = raw_head.decode("latin-1", errors="ignore")
        used_encoding = "latin-1"

    sep = ","
    try:
        import csv
        dialect = csv.Sniffer().sniff(head_sample[:4096], delimiters=',;\t|')
        sep = dialect.delimiter
    except Exception:
        first_line = head_sample.splitlines()[0] if head_sample.splitlines() else ""
        if first_line.count(";") > first_line.count(","):
            sep = ";"
        elif first_line.count("\t") > first_line.count(","):
            sep = "\t"

    df = pd.read_csv(filepath, sep=sep, encoding=used_encoding, low_memory=False)
    df = normalize_column_names(df)

    if "Label" not in df.columns:
        # Check if there is an alternate column resembling labels
        possible_labels = [c for c in df.columns if any(k in c.lower() for k in ["label", "class", "attack", "category", "target"])]
        if possible_labels:
            df = df.rename(columns={possible_labels[0]: "Label"})
        else:
            raise ValueError(f"Dataset file {filepath.name} does not contain a recognizable 'Label' column (e.g. Label, class, attack).")

    y_original_full = df["Label"].astype(str)
    # Match CTU-13 botnet flows, generic attack strings, or binary 1
    is_botnet_full = (
        y_original_full.str.contains("botnet|attack|malware|dos|ddos|scan|infiltrat", case=False, na=False)
        | y_original_full.isin(["1", "1.0", "True", "true", "True.0"])
    )

    if max_rows and len(df) > max_rows:
        # Stratified sampling: preserve botnet flows and sample background flows
        botnet_indices = df[is_botnet_full].index
        benign_indices = df[~is_botnet_full].index

        n_bot = len(botnet_indices)
        # Allocate up to half of max_rows to botnet, rest to benign
        n_bot_keep = min(n_bot, max_rows // 2)
        n_benign_keep = max_rows - n_bot_keep

        np.random.seed(42)
        sampled_bot = np.random.choice(botnet_indices, size=n_bot_keep, replace=False) if n_bot > 0 else []
        sampled_benign = np.random.choice(benign_indices, size=min(n_benign_keep, len(benign_indices)), replace=False)

        selected_indices = np.sort(np.concatenate([sampled_bot, sampled_benign])).astype(int)
        df = df.iloc[selected_indices].reset_index(drop=True)

    y_original = df["Label"].astype(str)
    is_botnet = (
        y_original.str.contains("botnet|attack|malware|dos|ddos|scan|infiltrat", case=False, na=False)
        | y_original.isin(["1", "1.0", "True", "true", "True.0"])
    )
    y_binary = is_botnet.astype(int)

    X = df.drop(columns=["Label"])
    return X, y_binary, y_original
