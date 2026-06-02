# Workflow Benchmark

This repository contains tools and scripts for running and reporting on workflow benchmarks.

## Overview

The `workflow_benchmark` project is designed to execute various benchmark suites, track historical runs, and generate comprehensive reports (in Markdown and TXT formats) on the performance and execution details of specified workflows.

## Key Files & Structure

- `run.py`: Main entry point to execute benchmarks.
- `benchmark_runner.py`: Contains the core logic for running the benchmark workflows.
- `generate_benchmarks.py`: Script to generate or configure benchmark suites.
- `run_workflow_benchmark.bat`: A Windows batch script for executing the benchmark runner.
- `workflow_benchmark.json`: Configuration or primary benchmark definition file.
- `benchmark_config.json`: Secondary configuration file.
- `core/`: Core library and utilities.
- `suites/`: Benchmark suite definitions.
- `results/` & `history/`: Directories where benchmark results and historical data are stored.
- `reporting/`: Code for generating benchmark reports.

## Usage

To run the workflow benchmark, you can use the main python script:

```bash
python run.py
```

Or, on Windows, use the provided batch script:

```bash
run_workflow_benchmark.bat
```

## Results and Reports

After running the benchmarks, reports are generated in the root directory (e.g., `workflow_benchmark_report.md`, `workflow_benchmark_report.txt`) and detailed results are saved to the `results/` directory.
