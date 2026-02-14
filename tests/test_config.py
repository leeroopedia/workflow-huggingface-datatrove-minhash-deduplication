"""Tests for pipeline configuration loading."""

import tempfile
from pathlib import Path

import pytest
import yaml

from src.config.pipeline_config import PipelineConfig, load_config


def test_default_config():
    """Default PipelineConfig should have expected values."""
    config = PipelineConfig()
    assert config.minhash.n_grams == 5
    assert config.minhash.num_buckets == 14
    assert config.minhash.hashes_per_bucket == 8
    assert config.hash.precision == 64
    assert config.hash.hash_fc == "xxhash"
    assert config.processing.total_tasks == 8
    assert config.executor.type == "local"


def test_load_config_from_yaml():
    """load_config should merge YAML overrides into defaults."""
    overrides = {
        "minhash": {"n_grams": 3, "num_buckets": 20},
        "hash": {"precision": 32},
        "processing": {"total_tasks": 100},
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False
    ) as f:
        yaml.dump(overrides, f)
        f.flush()
        config = load_config(f.name)

    assert config.minhash.n_grams == 3
    assert config.minhash.num_buckets == 20
    # Unchanged defaults
    assert config.minhash.hashes_per_bucket == 8
    assert config.hash.precision == 32
    assert config.processing.total_tasks == 100


def test_load_config_missing_file():
    """load_config should raise FileNotFoundError for missing files."""
    with pytest.raises(FileNotFoundError):
        load_config("/nonexistent/path.yaml")


def test_intermediate_paths():
    """IntermediateConfig properties should build correct paths."""
    config = PipelineConfig()
    config.intermediate.base_path = "s3://bucket/minhash"
    assert config.intermediate.signatures_path == "s3://bucket/minhash/signatures"
    assert config.intermediate.buckets_path == "s3://bucket/minhash/buckets"
    assert config.intermediate.remove_ids_path == "s3://bucket/minhash/remove_ids"
