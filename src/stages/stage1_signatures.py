"""
Stage 1: Compute MinHash Signatures

For each document, shingle the text into n-grams, hash each shingle, and
compute a MinHash signature organized into LSH bands.  Signatures are written
to intermediate binary files for downstream bucket matching.
"""

import logging
from typing import Any

from datatrove.pipeline.dedup.minhash import MinhashConfig, MinhashDedupSignature
from datatrove.utils.hashing import HashConfig
from datatrove.utils.typeshelper import Languages

from src.config.pipeline_config import PipelineConfig

logger = logging.getLogger(__name__)


def _resolve_language(language_str: str) -> str:
    """Map a language name string to a datatrove Languages constant."""
    lang_map: dict[str, str] = {
        "english": Languages.english,
        "chinese": Languages.chinese,
        "japanese": Languages.japanese,
        "korean": Languages.korean,
        "arabic": Languages.arabic,
        "hindi": Languages.hindi,
    }
    return lang_map.get(language_str.lower(), language_str)


def build_minhash_config(config: PipelineConfig) -> MinhashConfig:
    """Create a MinhashConfig from pipeline configuration.

    Args:
        config: Pipeline configuration.

    Returns:
        Configured MinhashConfig instance.
    """
    hash_config = HashConfig(
        precision=config.hash.precision,
        hash_fc=config.hash.hash_fc,
    )
    return MinhashConfig(
        n_grams=config.minhash.n_grams,
        num_buckets=config.minhash.num_buckets,
        hashes_per_bucket=config.minhash.hashes_per_bucket,
        seed=config.minhash.seed,
        hash_config=hash_config,
    )


def build_signature_stage(config: PipelineConfig) -> list[Any]:
    """Build the pipeline steps for Stage 1 (signature computation).

    Args:
        config: Pipeline configuration.

    Returns:
        List of datatrove pipeline steps for the signature stage.
    """
    minhash_config = build_minhash_config(config)
    language = _resolve_language(config.processing.language)

    logger.info(
        "Stage 1 config: n_grams=%d, num_buckets=%d, hashes_per_bucket=%d, "
        "hash=%s, language=%s",
        minhash_config.n_grams,
        minhash_config.num_buckets,
        minhash_config.hashes_per_bucket,
        minhash_config.hash_config,
        language,
    )

    return [
        MinhashDedupSignature(
            output_folder=config.intermediate.signatures_path,
            config=minhash_config,
            language=language,
        ),
    ]
