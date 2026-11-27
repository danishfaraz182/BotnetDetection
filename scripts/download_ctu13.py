"""
Official CTU-13 Dataset Download & Acquisition Tool.

Provides verified direct links to the Stratosphere Laboratory CTU-13 NetFlow captures,
supports downloading individual scenarios or the full benchmark suite with progress bars,
and verifies file integrity upon completion.
"""

import argparse
import os
import sys
from pathlib import Path
import requests
from tqdm import tqdm

# Ensure backend modules are on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.config import settings
from app.utils.dataset_checker import CTU13_SCENARIOS, ScenarioInfo, EXPECTED_NETFLOW_COLUMNS
import pandas as pd


def print_official_instructions():
    """Print academic and manual download guidelines for CTU-13."""
    print("=" * 80)
    print("   CTU-13 BOTNET DATASET - OFFICIAL SOURCE & DOWNLOAD GUIDELINES")
    print("=" * 80)
    print("Dataset Name: CTU-13 Botnet Traffic Dataset")
    print("Origin: Stratosphere Laboratory, Czech Technical University (CTU), Prague (2011)")
    print("Official Homepage: https://www.stratosphereips.org/datasets-ctu13")
    print("Public Repository: https://mcfp.felk.cvut.cz/publicDatasets/")
    print("-" * 80)
    print("DATA FORMAT:")
    print("This project utilizes Bidirectional NetFlow files (.binetflow).")
    print("Each record represents an aggregated network communication flow between two hosts,")
    print("containing 14 key NetFlow attributes (IPs, Ports, Protocols, Packets, Bytes, State,")
    print("and ground-truth labels assigned by CTU researchers).")
    print("-" * 80)
    print("AVAILABLE SCENARIOS:")
    print(f"{'ID':<4} {'Malware Family':<12} {'Filename':<28} {'Size (MB)':<10} {'Description'}")
    print("-" * 80)
    for sid, sc in CTU13_SCENARIOS.items():
        print(f"{sid:<4} {sc.botnet_family:<12} {sc.filename:<28} {sc.approx_size_mb:<10.2f} {sc.description}")
    print("-" * 80)
    print("MANUAL DOWNLOAD OPTION:")
    print("If you prefer downloading files manually using your web browser or wget/curl:")
    print("1. Visit any URL listed below or navigate to the public directory.")
    print(f"2. Place the downloaded .binetflow file into: {settings.CTU13_RAW_DIR.resolve()}")
    print("3. Run 'python scripts/check_dataset.py' to verify file integrity.")
    print("=" * 80)


def download_file(url: str, dest_path: Path) -> bool:
    """Download a file with streaming progress bar and resume capability."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = dest_path.with_suffix(".downloading")

    resume_header = {}
    mode = "wb"
    downloaded_bytes = 0

    if temp_path.exists():
        downloaded_bytes = temp_path.stat().st_size
        resume_header = {"Range": f"bytes={downloaded_bytes}-"}
        mode = "ab"

    try:
        response = requests.get(url, stream=True, headers=resume_header, timeout=30)

        # Check for Range response (206) or full response (200)
        if response.status_code == 416:  # Range Not Satisfiable -> file already complete
            total_size = downloaded_bytes
        elif response.status_code not in (200, 206):
            print(f"[!] Server returned HTTP {response.status_code} for {url}")
            return False
        else:
            content_length = response.headers.get("content-length")
            total_size = int(content_length) + downloaded_bytes if content_length else None

        block_size = 1024 * 64  # 64 KB chunks
        with tqdm(
            total=total_size,
            initial=downloaded_bytes,
            unit="B",
            unit_scale=True,
            unit_divisor=1024,
            desc=dest_path.name,
            ncols=85,
        ) as bar:
            if response.status_code in (200, 206):
                with open(temp_path, mode) as f:
                    for chunk in response.iter_content(chunk_size=block_size):
                        if chunk:
                            f.write(chunk)
                            bar.update(len(chunk))

        # Rename completed temp file to final destination
        if temp_path.exists():
            if dest_path.exists():
                dest_path.unlink()
            temp_path.rename(dest_path)

        # Quick validation
        df_sample = pd.read_csv(dest_path, nrows=5)
        cols = [c.strip() for c in df_sample.columns]
        missing = [c for c in EXPECTED_NETFLOW_COLUMNS if c not in cols]
        if missing:
            print(f"[!] Warning: Downloaded file is missing expected columns: {missing}")
            return False

        print(f"[+] Successfully downloaded and verified: {dest_path.name} ({dest_path.stat().st_size / (1024*1024):.2f} MB)")
        return True

    except Exception as e:
        print(f"[!] Download error for {dest_path.name}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="CTU-13 Dataset Acquisition & Download Utility")
    parser.add_argument("--list", action="store_true", help="List all CTU-13 scenarios and official links")
    parser.add_argument("--scenario", type=int, choices=range(1, 14), help="Scenario ID to download (1-13)")
    parser.add_argument("--all", action="store_true", help="Download all 13 CTU-13 scenarios")
    parser.add_argument("--quick-start", action="store_true", help="Download lightweight scenarios for fast initial experimentation (Scenario 11: Rbot ~14MB, Scenario 7: Sogou ~15MB)")
    parser.add_argument("--dest", type=Path, default=settings.CTU13_RAW_DIR, help="Destination directory for dataset files")

    args = parser.parse_args()

    if args.list or (not args.scenario and not args.all and not args.quick_start):
        print_official_instructions()
        if not args.list:
            print("\nUsage Examples:")
            print("  python scripts/download_ctu13.py --list                 # View scenario information & official links")
            print("  python scripts/download_ctu13.py --quick-start          # Download lightweight scenarios (Scenarios 7 & 11, ~29MB total)")
            print("  python scripts/download_ctu13.py --scenario 11          # Download specific scenario (e.g., Scenario 11: Rbot)")
            print("  python scripts/download_ctu13.py --all                  # Download all 13 scenarios (~2 GB total)")
        return

    dest_dir = args.dest
    dest_dir.mkdir(parents=True, exist_ok=True)

    targets: list[ScenarioInfo] = []
    if args.quick_start:
        targets = [CTU13_SCENARIOS[11], CTU13_SCENARIOS[7]]
        print(f"\n[*] Starting Quick-Start Download (Scenarios 11 & 7, ~29 MB total)...")
    elif args.scenario:
        targets = [CTU13_SCENARIOS[args.scenario]]
        print(f"\n[*] Downloading Scenario {args.scenario} ({targets[0].botnet_family})...")
    elif args.all:
        targets = list(CTU13_SCENARIOS.values())
        print(f"\n[*] Downloading all 13 CTU-13 scenarios (~2 GB total)...")

    for sc in targets:
        dest_file = dest_dir / sc.filename
        if dest_file.exists() and dest_file.stat().st_size > 1024 * 1024:
            print(f"[i] File already exists: {dest_file.name} ({dest_file.stat().st_size / (1024*1024):.2f} MB). Skipping.")
            continue
        print(f"\nDownloading Scenario {sc.scenario_id} [{sc.botnet_family}]: {sc.filename}")
        print(f"URL: {sc.url}")
        success = download_file(sc.url, dest_file)
        if not success:
            print(f"[!] Failed downloading Scenario {sc.scenario_id}. You can manually download from: {sc.url}")


if __name__ == "__main__":
    main()
