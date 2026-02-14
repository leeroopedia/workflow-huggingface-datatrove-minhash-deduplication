"""
Stage 2: Find Bucket Matches

Read all signatures for each LSH bucket, identify document pairs that share
at least one bucket (identical band signatures), and write candidate duplicate
pairs to intermediate files.
"""

import logging
from typing import Any

from datatrove.pipeline.dedup.minhash import MinhashDedupBuckets

from src.config.pipeline_config import PipelineConfig
from src.stages.stage1_signatures import build_minhash_config

logger = logging.getLogger(__name__)


def build_buckets_stage(config: PipelineConfig) -> list[Any]:
    """Build the pipeline steps for Stage 2 (bucket matching).

    Args:
        config: Pipeline configuration.

    Returns:
        List of datatrove pipeline steps for the bucket-matching stage.
    """
    minhash_config = build_minhash_config(config)

    logger.info(
        "Stage 2 config: reading signatures from '%s', writing buckets to '%s'",
        config.intermediate.signatures_path,
        config.intermediate.buckets_path,
    )

    return [
        MinhashDedupBuckets(
            input_folder=config.intermediate.signatures_path,
            output_folder=config.intermediate.buckets_path,
            config=minhash_config,
        ),
    ]
