"""
Executor factory.

Creates either a local or Slurm pipeline executor depending on configuration.
"""

import logging
from typing import Any

from src.config.pipeline_config import PipelineConfig

logger = logging.getLogger(__name__)


def create_executor(
    config: PipelineConfig,
    pipeline: list[Any],
    tasks: int,
    job_name: str = "minhash",
    logging_dir: str | None = None,
    depends: Any = None,
    mem_per_cpu_gb: int | None = None,
    cpus_per_task: int | None = None,
) -> Any:
    """Create a pipeline executor from configuration.

    Args:
        config: Pipeline configuration.
        pipeline: List of pipeline steps to execute.
        tasks: Number of parallel tasks.
        job_name: Name of the job (for Slurm).
        logging_dir: Directory for execution logs.
        depends: Previous executor stage this depends on.
        mem_per_cpu_gb: Memory per CPU in GB (Slurm only).
        cpus_per_task: CPUs per task (Slurm only).

    Returns:
        A configured pipeline executor.
    """
    if config.executor.type == "local":
        from datatrove.executor.local import LocalPipelineExecutor

        logger.info("Creating LocalPipelineExecutor with %d tasks", tasks)
        return LocalPipelineExecutor(
            pipeline=pipeline,
            tasks=tasks,
            logging_dir=logging_dir or config.executor.slurm.logging_dir,
        )

    elif config.executor.type == "slurm":
        from datatrove.executor.slurm import SlurmPipelineExecutor

        slurm = config.executor.slurm
        logger.info(
            "Creating SlurmPipelineExecutor: job=%s tasks=%d partition=%s",
            job_name, tasks, slurm.partition,
        )
        kwargs: dict[str, Any] = {
            "job_name": job_name,
            "pipeline": pipeline,
            "tasks": tasks,
            "time": slurm.time,
            "partition": slurm.partition,
            "logging_dir": logging_dir or slurm.logging_dir,
            "slurm_logs_folder": slurm.slurm_logs_folder,
            "qos": slurm.qos,
        }
        if depends is not None:
            kwargs["depends"] = depends
        if mem_per_cpu_gb is not None:
            kwargs["mem_per_cpu_gb"] = mem_per_cpu_gb
        if cpus_per_task is not None:
            kwargs["cpus_per_task"] = cpus_per_task
        return SlurmPipelineExecutor(**kwargs)

    else:
        raise ValueError(f"Unsupported executor type: {config.executor.type!r}")
