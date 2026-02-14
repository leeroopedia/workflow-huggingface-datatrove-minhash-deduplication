#!/usr/bin/env python3
"""
Run a single stage of the MinHash deduplication pipeline.

Useful for debugging or re-running a specific stage after a failure.

Usage:
    python scripts/run_stage.py --config config/default.yaml --stage 1
    python scripts/run_stage.py --config config/default.yaml --stage 3
    python scripts/run_stage.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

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

STAGE_DESCRIPTIONS = {
    1: "Compute MinHash Signatures",
    2: "Find Bucket Matches",
    3: "Cluster Duplicates",
    4: "Filter Duplicates",
}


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
        "--stage",
        type=int,
        required=True,
        choices=[1, 2, 3, 4],
        help="Stage number to run (1-4)",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    stage = args.stage

    logger.info("=== Stage %d: %s ===", stage, STAGE_DESCRIPTIONS[stage])

    if stage == 1:
        input_reader = build_input_reader(config)
        pipeline = [input_reader] + build_signature_stage(config)
        tasks = config.processing.total_tasks
    elif stage == 2:
        pipeline = build_buckets_stage(config)
        tasks = config.minhash.num_buckets
    elif stage == 3:
        pipeline = build_cluster_stage(config)
        tasks = 1
    elif stage == 4:
        input_reader = build_input_reader(config)
        pipeline = [input_reader] + build_filter_stage(config)
        tasks = config.processing.total_tasks

    executor = create_executor(
        config,
        pipeline=pipeline,
        tasks=tasks,
        job_name=f"mh{stage}",
        logging_dir=f"{config.intermediate.base_path}/logs/stage{stage}",
    )
    executor.run()
    logger.info("Stage %d completed successfully.", stage)


if __name__ == "__main__":
    main()
