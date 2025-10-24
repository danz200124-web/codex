# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a rock discontinuity analysis system (岩体不连续面自动检测与表征系统) for automatic detection and characterization of rock discontinuities using UAV-SfM photogrammetry and 3D point cloud processing.

## Development Commands

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Install package in development mode:**
```bash
pip install -e .
```

**Run tests:**
```bash
python -m unittest discover test/
```

**Run main analysis:**
```bash
python src/main.py <input_file> -o <output_dir> -c <config_file>
```

**Run demo:**
```bash
python esamples/demo.py
```

## Architecture

The system follows a modular pipeline architecture with the following main components:

### Core Pipeline (src/main.py)
- `RockDiscontinuityAnalyzer`: Main orchestrator class that runs the complete analysis workflow
- Pipeline stages: load → preprocess → estimate normals → detect discontinuity sets → calculate parameters → visualize → save

### Module Structure
- **point_cloud_processing/**: Point cloud loading, preprocessing, and normal estimation
  - `PointCloudLoader`: Supports .txt, .xyz, .ply, .pcd, .pts formats
  - `PointCloudPreprocessor`: Voxel downsampling and outlier removal
  - `NormalEstimator`: Surface normal computation

- **discontinuity_detection/**: Core detection algorithms
  - `DiscontinuityDetector`: Main detection coordinator using clustering and plane fitting
  - `StereonetAnalyzer`: Stereographic projection analysis
  - `KDEAnalyzer`: Kernel density estimation for pole clustering
  - `DBSCANClusterer`: DBSCAN clustering for grouping similar orientations
  - `PlaneFitter`: Plane fitting for discontinuity surfaces

- **parameter_calculation/**: Geometric parameter computation
  - `OrientationCalculator`: Dip/dip direction calculation
  - `TraceAnalyzer`: Trace length analysis
  - `SpacingCalculator`: Spacing measurement
  - `FrequencyCalculator`: Frequency analysis

- **visualization/**: Results visualization
  - `Visualizer`: 3D point clouds, stereonets, density contours, statistics

### Configuration
- Configuration managed via `config.json` with parameters for preprocessing, normal estimation, clustering, KDE analysis
- Default values provided in code if config file not found

### Key Dependencies
- open3d: 3D point cloud processing
- scikit-learn: Machine learning algorithms (DBSCAN)
- mplstereonet: Stereographic projections
- numpy/scipy: Numerical computations
- matplotlib/pyvista: Visualization

## Code Conventions
- Chinese comments and docstrings throughout codebase
- Logging via Python logging module with structured messages
- Error handling with try/catch and appropriate logging
- Open3D geometry objects for point cloud representation
- NumPy arrays for numerical data processing