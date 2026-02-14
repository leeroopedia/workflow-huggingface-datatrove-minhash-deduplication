"""
Stage 4: Filter Duplicates

Re-read the original input data and remove all documents whose IDs appear in
the removal set from Stage 3.  Optionally count tokens before and after
deduplication and write excluded documents to a separate output.
"""

import logging
from typing import Any

from datatrove.pipeline.dedup.minhash import MinhashDedupFilter
from datatrove.pipeline.tokens import TokensCounter
from datatrove.pipeline.writers.jsonl import JsonlWriter

from src.config.pipeline_config import PipelineConfig

logger = logging.getLogger(__name__)


def build_filter_stage(config: PipelineConfig) -> list[Any]:
    """Build the pipeline steps for Stage 4 (filtering).

    Args:
        config: Pipeline configuration.

    Returns:
        List of datatrove pipeline steps for the filtering stage.
    """
    steps: list[Any] = []

    # Optional token counter (before dedup)
    if config.processing.count_tokens:
        steps.append(TokensCounter())

    # Build the exclusion writer if configured
    exclusion_writer = None
    if config.output.exclusion_folder:
        exclusion_writer = JsonlWriter(
            output_folder=config.output.exclusion_folder,
            compression=config.output.compression,
        )

    steps.append(
        MinhashDedupFilter(
            input_folder=config.intermediate.remove_ids_path,
            exclusion_writer=exclusion_writer,
        ),
    )

    # Write deduplicated output
    steps.append(
        JsonlWriter(
            output_folder=config.output.data_folder,
            compression=config.output.compression,
        ),
    )

    logger.info(
        "Stage 4 config: remove_ids from '%s', output to '%s', "
        "exclusion to '%s', count_tokens=%s",
        config.intermediate.remove_ids_path,
        config.output.data_folder,
        config.output.exclusion_folder,
        config.processing.count_tokens,
    )

    return steps
