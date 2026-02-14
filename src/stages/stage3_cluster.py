"""
Stage 3: Cluster Duplicates

Merge all bucket-match results and build connected components using a
union-find data structure.  Each connected component forms a cluster of
near-duplicate documents; all but one document per cluster are marked for
removal.  This stage must run as a single task.
"""

import logging
from typing import Any

from datatrove.pipeline.dedup.minhash import MinhashDedupCluster

from src.config.pipeline_config import PipelineConfig
from src.stages.stage1_signatures import build_minhash_config

logger = logging.getLogger(__name__)


def build_cluster_stage(config: PipelineConfig) -> list[Any]:
    """Build the pipeline steps for Stage 3 (clustering).

    Args:
        config: Pipeline configuration.

    Returns:
        List of datatrove pipeline steps for the clustering stage.
    """
    minhash_config = build_minhash_config(config)

    logger.info(
        "Stage 3 config: reading buckets from '%s', writing remove IDs to '%s'",
        config.intermediate.buckets_path,
        config.intermediate.remove_ids_path,
    )

    return [
        MinhashDedupCluster(
            input_folder=config.intermediate.buckets_path,
            output_folder=config.intermediate.remove_ids_path,
            config=minhash_config,
        ),
    ]
