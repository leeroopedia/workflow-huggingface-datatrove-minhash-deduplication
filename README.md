# MinHash Deduplication Pipeline

> Large-scale fuzzy near-duplicate document removal using MinHash Locality-Sensitive Hashing, powered by Hugging Face [Datatrove](https://github.com/huggingface/datatrove).

## Overview

### What is this?

A four-stage pipeline that detects and removes near-duplicate documents from large text corpora. Unlike exact matching, MinHash finds documents that are *similar but not identical* -- catching boilerplate pages with minor variations, reformatted copies, and templated content that differ by only a few words.

### Why use this?

Training language models on repetitive data degrades model quality. At web scale (billions of documents), exact string matching is insufficient because duplicates rarely match character-for-character. MinHash LSH provides a probabilistic solution that scales to massive datasets by reducing the comparison space from O(n^2) to near-linear through locality-sensitive hashing.

### When to use this?

Use this pipeline when preparing text data for LLM pretraining or any task where near-duplicate content would harm downstream quality. It is designed to run *after* initial text extraction and quality filtering (e.g., after processing Common Crawl WARC archives).

**Example use cases:**
- Deduplicating Common Crawl or web-scraped corpora before LLM pretraining
- Removing near-duplicate articles across multiple news sources
- Cleaning a dataset where templates produce thousands of near-identical pages

---

## Quick Start

### Prerequisites

- Python 3.10+
- `pip` package manager
- For large-scale runs: a Slurm cluster (optional; local execution works for smaller datasets)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-huggingface-datatrove-minhash-deduplication.git
cd workflow-huggingface-datatrove-minhash-deduplication
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the full pipeline with default settings (local executor, 8 tasks)
python scripts/run_pipeline.py --config config/default.yaml

# Run only stage 1 (compute signatures)
python scripts/run_stage.py --config config/default.yaml --stage 1

# Run specific stages
python scripts/run_pipeline.py --config config/default.yaml --stages 1 2
```

Place your input JSONL files in `data/input/` (or update `input.data_folder` in the config). Each line should be a JSON object with at least a `"text"` field.

---

## Project Structure

```
workflow-huggingface-datatrove-minhash-deduplication/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default pipeline configuration
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── pipeline_config.py    # Configuration loading and validation
│   ├── stages/
│   │   ├── __init__.py
│   │   ├── stage1_signatures.py  # Compute MinHash signatures
│   │   ├── stage2_buckets.py     # Find bucket matches (LSH)
│   │   ├── stage3_cluster.py     # Cluster duplicates (union-find)
│   │   └── stage4_filter.py      # Filter duplicates from input
│   └── utils/
│       ├── __init__.py
│       ├── readers.py            # Input reader factory (JSONL / HuggingFace)
│       └── executor.py           # Executor factory (local / Slurm)
├── scripts/
│   ├── run_pipeline.py           # Run all four stages end-to-end
│   └── run_stage.py              # Run a single stage
└── tests/
    └── test_config.py            # Configuration tests
```

**Why this structure?** The pipeline has four clearly separated stages that communicate through intermediate files. Each stage module (`src/stages/stage*.py`) encapsulates its own construction logic. Configuration is centralized in YAML and loaded through a typed dataclass hierarchy. The `scripts/` directory provides two entry points: one for the full pipeline and one for running individual stages (useful during debugging or after a partial failure).

---

## Configuration

All parameters live in a single YAML file. Copy `config/default.yaml` and customize it.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `input.data_folder` | Path to input JSONL files (local or S3) | `data/input/` |
| `input.reader_type` | Reader backend: `"jsonl"` or `"huggingface"` | `jsonl` |
| `minhash.n_grams` | Number of words per shingle | `5` |
| `minhash.num_buckets` | Number of LSH bands | `14` |
| `minhash.hashes_per_bucket` | Hash functions per band | `8` |
| `hash.precision` | Hash bit width: `32` or `64` | `64` |
| `hash.hash_fc` | Hash function: `"xxhash"` or `"sha1"` | `xxhash` |
| `processing.language` | Language for word tokenization | `english` |
| `processing.total_tasks` | Parallel tasks for stages 1 and 4 | `8` |
| `executor.type` | Executor: `"local"` or `"slurm"` | `local` |

### Similarity Threshold

The default configuration (`num_buckets=14`, `hashes_per_bucket=8`) produces an approximate Jaccard similarity threshold of ~0.72. At this threshold:

- Document pairs with Jaccard similarity >= 0.8 have a ~92% chance of being detected
- Document pairs with Jaccard similarity >= 0.9 have a ~99% chance of being detected

To adjust the threshold, change `num_buckets` and `hashes_per_bucket`. More buckets with fewer hashes per bucket lowers the threshold (catches more distant duplicates but increases false positives).

---

## Detailed Usage

### Step-by-Step Guide

The pipeline runs four sequential stages:

**Stage 1 -- Compute MinHash Signatures**
Each document is shingled into word n-grams, each shingle is hashed, and a MinHash signature is computed for each LSH band. Output: binary `.minhash.sig` files per bucket.

**Stage 2 -- Find Bucket Matches**
Signatures within each bucket are compared. Document pairs sharing an identical band signature are flagged as candidate duplicates. Output: binary `.dups` files with `(file_id, doc_id)` pairs.

**Stage 3 -- Cluster Duplicates**
All candidate pairs are merged into connected components using union-find. One document per cluster is designated as the "keeper." This stage runs as a single task and requires enough memory to hold the entire duplicate graph. Output: binary `.remove` files listing document IDs to discard.

**Stage 4 -- Filter Duplicates**
The original input is re-read and documents marked for removal are filtered out. Optionally, tokens are counted before/after for statistics, and excluded documents are written separately. Output: deduplicated JSONL files.

### Using S3 Storage

Set paths to S3 URIs in your config:

```yaml
input:
  data_folder: "s3://my-bucket/processed-data/"
output:
  data_folder: "s3://my-bucket/deduplicated/"
intermediate:
  base_path: "s3://my-bucket/minhash-intermediate/"
```

### Using a Slurm Cluster

```yaml
executor:
  type: "slurm"
  slurm:
    partition: "cpu"
    time: "5:00:00"
    qos: "normal"
    mem_per_cpu_gb: 4
```

Stage 3 (clustering) always runs on a single task with high memory. The pipeline automatically sets `mem_per_cpu_gb=70` and `cpus_per_task=2` for that stage.

### Reading from HuggingFace Hub

```yaml
input:
  reader_type: "huggingface"
  hf_dataset: "allenai/c4"
  hf_dataset_options:
    name: "en"
    split: "train"
```

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/
```

---

## References

- [Hugging Face Datatrove](https://github.com/huggingface/datatrove) -- the underlying data processing library
- [MinHash LSH for Near-Duplicate Detection](https://arxiv.org/abs/1702.01017) -- algorithmic background
- [FineWeb Dataset](https://huggingface.co/datasets/HuggingFaceFW/fineweb) -- production use of this pipeline at scale

---

## License

This project follows the license terms of the [Hugging Face Datatrove](https://github.com/huggingface/datatrove) library (Apache 2.0).
