"""
Load and validate pipeline configuration from YAML files.

Provides a structured configuration object used by all pipeline stages.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Optional

import yaml


@dataclass
class InputConfig:
    data_folder: str = "data/input/"
    reader_type: Literal["jsonl", "huggingface"] = "jsonl"
    hf_dataset: Optional[str] = None
    hf_dataset_options: Optional[dict[str, Any]] = None


@dataclass
class OutputConfig:
    data_folder: str = "data/output/deduplicated/"
    exclusion_folder: Optional[str] = "data/output/removed/"
    compression: str = "gzip"


@dataclass
class MinhashParams:
    n_grams: int = 5
    num_buckets: int = 14
    hashes_per_bucket: int = 8
    seed: int = 1


@dataclass
class HashParams:
    precision: Literal[32, 64] = 64
    hash_fc: Literal["sha1", "xxhash"] = "xxhash"


@dataclass
class ProcessingConfig:
    language: str = "english"
    total_tasks: int = 8
    count_tokens: bool = True


@dataclass
class IntermediateConfig:
    base_path: str = "data/intermediate/minhash/"
    signatures_subfolder: str = "signatures"
    buckets_subfolder: str = "buckets"
    remove_ids_subfolder: str = "remove_ids"

    @property
    def signatures_path(self) -> str:
        return f"{self.base_path.rstrip('/')}/{self.signatures_subfolder}"

    @property
    def buckets_path(self) -> str:
        return f"{self.base_path.rstrip('/')}/{self.buckets_subfolder}"

    @property
    def remove_ids_path(self) -> str:
        return f"{self.base_path.rstrip('/')}/{self.remove_ids_subfolder}"


@dataclass
class SlurmConfig:
    partition: str = "cpu"
    time: str = "5:00:00"
    logging_dir: str = "logs/"
    slurm_logs_folder: str = "slurm_logs/"
    qos: str = "normal"
    mem_per_cpu_gb: int = 4


@dataclass
class ExecutorConfig:
    type: Literal["local", "slurm"] = "local"
    slurm: SlurmConfig = field(default_factory=SlurmConfig)


@dataclass
class PipelineConfig:
    """Top-level configuration for the MinHash deduplication pipeline."""

    input: InputConfig = field(default_factory=InputConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    minhash: MinhashParams = field(default_factory=MinhashParams)
    hash: HashParams = field(default_factory=HashParams)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    intermediate: IntermediateConfig = field(default_factory=IntermediateConfig)
    executor: ExecutorConfig = field(default_factory=ExecutorConfig)


def _merge_dataclass(dc_instance: Any, overrides: dict[str, Any]) -> None:
    """Recursively merge a dict of overrides into a dataclass instance."""
    if overrides is None:
        return
    for key, value in overrides.items():
        if not hasattr(dc_instance, key):
            raise ValueError(f"Unknown config key: {key}")
        current = getattr(dc_instance, key)
        if isinstance(value, dict) and hasattr(current, "__dataclass_fields__"):
            _merge_dataclass(current, value)
        else:
            setattr(dc_instance, key, value)


def load_config(config_path: str | Path) -> PipelineConfig:
    """Load pipeline configuration from a YAML file.

    Args:
        config_path: Path to YAML configuration file.

    Returns:
        Validated PipelineConfig instance.

    Raises:
        FileNotFoundError: If config file does not exist.
        ValueError: If unknown configuration keys are present.
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path) as f:
        raw = yaml.safe_load(f) or {}

    config = PipelineConfig()
    _merge_dataclass(config, raw)
    return config
