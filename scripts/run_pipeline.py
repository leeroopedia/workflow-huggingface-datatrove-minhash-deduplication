#!/usr/bin/env python3
"""
Run the full MinHash deduplication pipeline (all four stages).

Usage:
    python scripts/run_pipeline.py --config config/default.yaml
    python scripts/run_pipeline.py --config config/default.yaml --stages 1 2 3 4
    python scripts/run_pipeline.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Allow running from the repository root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.stages import (
    build_buckets_stage,
    build_cluster_stage,
    build_filter_stage,
    build_signature_stage,
)
from src.utils.executor import create_executor
from src.utils.readers import build_input_reader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to YAML configuration file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--stages",
        type=int,
        nargs="+",
        default=[1, 2, 3, 4],
        choices=[1, 2, 3, 4],
        help="Which stages to run (default: all four). Example: --stages 1 2",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    input_reader = build_input_reader(config)

    stages_to_run = sorted(set(args.stages))
    logger.info("Running stages: %s", stages_to_run)

    executors = {}

    # --- Stage 1: Compute MinHash Signatures ---
    if 1 in stages_to_run:
        logger.info("=== Stage 1: Compute MinHash Signatures ===")
        pipeline_1 = [input_reader] + build_signature_stage(config)
        executors[1] = create_executor(
            config,
            pipeline=pipeline_1,
            tasks=config.processing.total_tasks,
            job_name="mh1_signatures",
            logging_dir=f"{config.intermediate.base_path}/logs/signatures",
        )

    # --- Stage 2: Find Bucket Matches ---
    if 2 in stages_to_run:
        logger.info("=== Stage 2: Find Bucket Matches ===")
        pipeline_2 = build_buckets_stage(config)
        executors[2] = create_executor(
            config,
            pipeline=pipeline_2,
            tasks=config.minhash.num_buckets,
            job_name="mh2_buckets",
            logging_dir=f"{config.intermediate.base_path}/logs/buckets",
            depends=executors.get(1),
        )

    # --- Stage 3: Cluster Duplicates ---
    if 3 in stages_to_run:
        logger.info("=== Stage 3: Cluster Duplicates ===")
        pipeline_3 = build_cluster_stage(config)
        executors[3] = create_executor(
            config,
            pipeline=pipeline_3,
            tasks=1,
            job_name="mh3_cluster",
            logging_dir=f"{config.intermediate.base_path}/logs/clusters",
            depends=executors.get(2),
            mem_per_cpu_gb=70,
            cpus_per_task=2,
        )

    # --- Stage 4: Filter Duplicates ---
    if 4 in stages_to_run:
        logger.info("=== Stage 4: Filter Duplicates ===")
        pipeline_4 = [input_reader] + build_filter_stage(config)
        executors[4] = create_executor(
            config,
            pipeline=pipeline_4,
            tasks=config.processing.total_tasks,
            job_name="mh4_filter",
            logging_dir=f"{config.intermediate.base_path}/logs/filter",
            depends=executors.get(3),
        )

    # Run the last stage (which chains dependencies for Slurm)
    last_stage = max(stages_to_run)
    logger.info("Launching execution (final stage: %d)...", last_stage)
    executors[last_stage].run()
    logger.info("Pipeline completed successfully.")


if __name__ == "__main__":
    main()
