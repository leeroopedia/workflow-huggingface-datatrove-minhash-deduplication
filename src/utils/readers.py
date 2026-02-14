"""
Input reader factory.

Creates the appropriate datatrove reader based on pipeline configuration.
"""

import logging
from typing import Any

from datatrove.pipeline.readers import JsonlReader

from src.config.pipeline_config import PipelineConfig

logger = logging.getLogger(__name__)


def build_input_reader(config: PipelineConfig) -> Any:
    """Create an input reader from pipeline configuration.

    Args:
        config: Pipeline configuration.

    Returns:
        A datatrove reader pipeline step.

    Raises:
        ValueError: If reader_type is not supported.
    """
    if config.input.reader_type == "jsonl":
        logger.info("Using JsonlReader from '%s'", config.input.data_folder)
        return JsonlReader(data_folder=config.input.data_folder)

    elif config.input.reader_type == "huggingface":
        from datatrove.pipeline.readers import HuggingFaceDatasetReader

        if not config.input.hf_dataset:
            raise ValueError(
                "hf_dataset must be set when reader_type is 'huggingface'"
            )
        logger.info("Using HuggingFaceDatasetReader for '%s'", config.input.hf_dataset)
        return HuggingFaceDatasetReader(
            dataset=config.input.hf_dataset,
            dataset_options=config.input.hf_dataset_options,
        )

    else:
        raise ValueError(f"Unsupported reader_type: {config.input.reader_type!r}")
