# 岩体不连续面自动检测与表征系统 - 详细使用说明

## 目录
1. [系统简介](#系统简介)
2. [环境配置](#环境配置)
3. [快速开始](#快速开始)
4. [功能模块详解](#功能模块详解)
5. [参数配置说明](#参数配置说明)
6. [文件格式说明](#文件格式说明)
7. [输出结果说明](#输出结果说明)
8. [常见问题](#常见问题)

## 系统简介

本系统是基于UAV-SfM摄影测量和3D点云处理技术的岩体不连续面自动检测与表征系统。主要用于：

- **自动检测**：从3D点云数据中自动识别岩体不连续面
- **参数提取**：计算不连续面的产状、迹长、间距、频率等关键参数
- **可视化分析**：提供立体投影图、密度云图、3D可视化等多种分析工具
- **批量处理**：支持多种点云格式，批量处理大规模数据

## 环境配置

### 1. 系统要求
- Python 3.7 或以上版本
- 操作系统：Windows/Linux/MacOS
- 内存：建议8GB以上
- 显卡：支持OpenGL（用于3D可视化）

### 2. 安装依赖

#### 方法一：使用pip安装
```bash
# 克隆或下载项目到本地
cd rock_discontinuity_analysis

# 安装所有依赖
pip install -r requirements.txt

# 以开发模式安装本项目（可选，便于调试）
pip install -e .
```

#### 方法二：使用conda创建虚拟环境
```bash
# 创建虚拟环境
conda create -n rock_analysis python=3.9 -y

# 激活环境
conda activate rock_analysis  # Windows/Linux
# 或
source activate rock_analysis  # MacOS

# 安装依赖
pip install -r requirements.txt
pip install -e .
```

### 3. 依赖包说明

| 依赖包 | 版本 | 用途 |
|--------|------|------|
| numpy | ≥1.21.0 | 数值计算基础库 |
| scipy | ≥1.7.0 | 科学计算库 |
| scikit-learn | ≥1.0.0 | 机器学习算法（DBSCAN聚类） |
| open3d | ≥0.13.0 | 3D点云处理核心库 |
| matplotlib | ≥3.4.0 | 2D图表绘制 |
| pandas | ≥1.3.0 | 数据分析和处理 |
| opencv-python | ≥4.5.0 | 图像处理 |
| pyvista | ≥0.32.0 | 3D可视化 |
| mplstereonet | ≥0.6.2 | 立体投影图绘制 |
| numba | ≥0.54.0 | JIT编译加速 |
| tqdm | ≥4.62.0 | 进度条显示 |

## 快速开始

### 1. 基本使用

```bash
# 最简单的使用方式
python src/main.py examples/sample_data/zzm.ply -o output/

# 指定配置文件
python src/main.py examples/sample_data/zzm.ply -o output/ -c config.json

# 查看帮助
python src/main.py --help
```

### 2. 命令行参数

| 参数 | 必需 | 说明 | 示例 |
|------|------|------|------|
| input | 是 | 输入点云文件路径 | `data/rock.ply` |
| -o, --output | 否 | 输出目录（默认./output） | `-o results/` |
| -c, --config | 否 | 配置文件路径 | `-c myconfig.json` |

### 3. 运行演示程序

```bash
# 运行演示脚本
python esamples/demo.py
```

## 功能模块详解

### 1. 点云处理模块 (point_cloud_processing/)

#### PointCloudLoader (`loader.py`)
**功能**：加载各种格式的点云文件

**支持格式**：
- `.txt` - 纯文本格式（X Y Z 或 X Y Z R G B）
- `.xyz` - XYZ格式
- `.ply` - Polygon格式（推荐）
- `.pcd` - Point Cloud Data格式
- `.pts` - PTS格式

**使用示例**：
```python
from point_cloud_processing.loader import PointCloudLoader

loader = PointCloudLoader()
point_cloud = loader.load("path/to/pointcloud.ply")
```

#### PointCloudPreprocessor (`preprocessing.py`)
**功能**：点云预处理，包括下采样和去噪

**主要方法**：
- `voxel_downsample()`: 体素下采样，减少点云密度
- `remove_outliers()`: 统计离群点去除

**参数说明**：
- `voxel_size`: 体素大小（米），越大点云越稀疏
- `nb_neighbors`: 邻域点数，用于离群点检测
- `std_ratio`: 标准差倍数，用于判定离群点

#### NormalEstimator (`normal_estimation.py`)
**功能**：估计每个点的法向量

**参数说明**：
- `search_radius`: 搜索半径（米），影响法向量估计的局部范围
- `max_nn`: 最大邻近点数，限制参与计算的点数

### 2. 不连续面检测模块 (discontinuity_detection/)

#### DiscontinuityDetector (`detector.py`)
**功能**：主检测器，协调各个检测算法

**工作流程**：
1. 接收点云和法向量
2. 结合立体投影和KDE分析结果
3. 使用DBSCAN聚类分组
4. 拟合平面方程

#### StereonetAnalyzer (`stereonet.py`)
**功能**：立体投影分析，将法向量投影到赤平投影网

**输出**：
- 极点分布
- 主要优势方向

#### KDEAnalyzer (`kde_analysis.py`)
**功能**：核密度估计，识别法向量的聚集区域

**参数说明**：
- `bin_size`: KDE网格大小（默认256），影响密度图精度
- `min_angle_between_sets`: 主要组间最小角度（度），用于区分不同组

#### DBSCANClusterer (`clustering.py`)
**功能**：基于密度的空间聚类

**参数说明**：
- `eps`: 邻域半径，控制聚类紧密度
- `min_samples`: 最小样本数，核心点的最小邻居数
- `angle_threshold`: 角度阈值（度），判定是否属于同一组

#### PlaneFitter (`plane_fitting.py`)
**功能**：拟合不连续面的平面方程

**输出**：
- 平面方程参数
- 拟合误差

### 3. 参数计算模块 (parameter_calculation/)

#### OrientationCalculator (`orientation.py`)
**功能**：计算不连续面产状（倾向/倾角）

**输出**：
- `dip_direction`: 倾向（0-360度）
- `dip_angle`: 倾角（0-90度）

#### TraceAnalyzer (`trace_analysis.py`)
**功能**：分析不连续面迹长

**输出**：
- 平均迹长
- 迹长分布统计

#### SpacingCalculator (`spacing.py`)
**功能**：计算不连续面间距

**输出**：
- 平均间距
- 间距标准差

#### FrequencyCalculator (`frequency.py`)
**功能**：计算不连续面频率

**输出**：
- 线频率（每米）
- 面频率（每平方米）

### 4. 可视化模块 (visualization/)

#### Visualizer (`visualizer.py`)
**功能**：综合可视化控制器

**主要功能**：
- `show_point_cloud()`: 3D点云可视化
- `plot_stereonet()`: 立体投影图
- `plot_density_contour()`: 密度等值线图
- `plot_statistics()`: 参数统计图表

## 参数配置说明

### 配置文件结构 (config.json)

```json
{
  "preprocessing": {
    "voxel_size": 0.05,           // 体素下采样大小（米）
                                   // 范围：0.01-0.5
                                   // 建议：密集点云用0.02-0.05，稀疏点云用0.1-0.2

    "remove_outliers": true,       // 是否去除离群点
                                   // 建议：噪声较多时设为true

    "outlier_nb_neighbors": 20,    // 离群点检测邻域大小
                                   // 范围：10-50
                                   // 建议：点云密集用30-50，稀疏用10-20

    "outlier_std_ratio": 2.0       // 离群点判定标准差倍数
                                   // 范围：1.0-3.0
                                   // 建议：严格去噪用1.5，宽松用2.5
  },

  "normal_estimation": {
    "search_radius": 0.3,          // 法向量估计搜索半径（米）
                                   // 范围：0.1-1.0
                                   // 建议：根据点云密度调整，密集用0.1-0.3

    "max_nn": 30                   // 最大邻近点数
                                   // 范围：10-100
                                   // 建议：平滑表面用50-100，粗糙表面用20-30
  },

  "clustering": {
    "eps": 0.1,                    // DBSCAN聚类半径
                                   // 范围：0.05-0.5
                                   // 建议：根据数据密度调整

    "min_samples": 50,             // 核心点最小样本数
                                   // 范围：10-200
                                   // 建议：大型不连续面用100-200，小型用30-50

    "angle_threshold": 30          // 同组角度阈值（度）
                                   // 范围：10-45
                                   // 建议：平整表面用10-20，粗糙表面用30-40
  },

  "kde": {
    "bin_size": 256,               // KDE网格分辨率
                                   // 范围：64-512
                                   // 建议：精细分析用256-512，快速分析用64-128

    "min_angle_between_sets": 20,  // 不同组最小夹角（度）
                                   // 范围：10-45
                                   // 建议：区分相近组用15-20，明显不同组用30-45

    "max_sets": 10                 // 最大检测组数
                                   // 范围：3-20
                                   // 建议：简单岩体用3-5，复杂岩体用10-15
  },

  "analysis": {
    "min_points_per_set": 100,    // 每组最少点数
                                   // 范围：50-500
                                   // 建议：确保统计可靠性用200-300

    "max_fitting_error": 0.1      // 最大拟合误差（米）
                                   // 范围：0.01-0.5
                                   // 建议：高精度用0.01-0.05，一般用0.1-0.2
  }
}
```

### 参数调优建议

#### 场景1：密集点云（>100万点）
```json
{
  "preprocessing": {
    "voxel_size": 0.02,
    "outlier_nb_neighbors": 50
  },
  "normal_estimation": {
    "search_radius": 0.1,
    "max_nn": 50
  }
}
```

#### 场景2：噪声较多的点云
```json
{
  "preprocessing": {
    "remove_outliers": true,
    "outlier_std_ratio": 1.5
  },
  "clustering": {
    "min_samples": 100
  }
}
```

#### 场景3：复杂岩体结构
```json
{
  "kde": {
    "bin_size": 512,
    "max_sets": 15,
    "min_angle_between_sets": 15
  },
  "clustering": {
    "angle_threshold": 20
  }
}
```

## 文件格式说明

### 输入格式

#### 1. TXT/XYZ格式
```
# 格式1：仅坐标
X1 Y1 Z1
X2 Y2 Z2
...

# 格式2：坐标+颜色
X1 Y1 Z1 R1 G1 B1
X2 Y2 Z2 R2 G2 B2
...

# 格式3：坐标+法向量
X1 Y1 Z1 NX1 NY1 NZ1
X2 Y2 Z2 NX2 NY2 NZ2
...
```

#### 2. PLY格式（推荐）
- 二进制或ASCII格式
- 自动识别属性（坐标、颜色、法向量等）
- 保持数据精度

#### 3. PCD格式
- Point Cloud Library标准格式
- 支持有序和无序点云

### 输出文件

#### 1. parameters.json
包含所有检测到的不连续面组的参数：
```json
{
  "set_1": {
    "orientation": {
      "dip_direction": 135.2,
      "dip_angle": 65.8
    },
    "trace_length": {
      "mean": 12.5,
      "std": 3.2,
      "max": 25.1,
      "min": 5.3
    },
    "spacing": {
      "mean": 0.85,
      "std": 0.15
    },
    "frequency": {
      "linear": 1.18,
      "areal": 1.39
    }
  },
  "set_2": {
    ...
  }
}
```

#### 2. discontinuity_set_N.ply
每个不连续面组的点云数据，包含：
- 点坐标
- 法向量
- 颜色标记

#### 3. 可视化图表
- stereonet.png - 立体投影图
- density_contour.png - 密度等值线图
- statistics.png - 参数统计图
- 3d_view.html - 交互式3D视图

## 输出结果说明

### 1. 产状参数
- **倾向(Dip Direction)**：0-360°，正北为0°，顺时针增加
- **倾角(Dip Angle)**：0-90°，水平为0°，垂直为90°

### 2. 迹长统计
- **平均迹长**：不连续面暴露长度的平均值
- **最大/最小迹长**：观测范围内的极值
- **标准差**：迹长分布的离散程度

### 3. 间距参数
- **平均间距**：同组不连续面之间的平均距离
- **间距标准差**：间距分布的变异性

### 4. 频率参数
- **线频率**：单位长度内不连续面数量（条/米）
- **面频率**：单位面积内不连续面数量（条/平方米）

## 常见问题

### Q1: 内存不足错误
**解决方案**：
1. 增大voxel_size参数进行更激进的下采样
2. 分块处理大型点云
3. 使用64位Python和增加系统虚拟内存

### Q2: 无法检测到不连续面
**可能原因及解决**：
1. 点云密度太低 → 减小voxel_size
2. 法向量估计不准 → 调整search_radius和max_nn
3. 聚类参数不当 → 调整eps和min_samples
4. 角度阈值太严 → 增大angle_threshold

### Q3: 检测结果包含太多噪声
**解决方案**：
1. 启用离群点去除
2. 减小outlier_std_ratio
3. 增大min_points_per_set
4. 减小max_fitting_error

### Q4: 可视化窗口无法显示
**解决方案**：
1. 检查OpenGL驱动
2. 使用远程桌面时启用GPU加速
3. 降低可视化质量或导出为静态图片

### Q5: 如何处理倾斜摄影数据
**建议流程**：
1. 先使用摄影测量软件生成点云
2. 导出为PLY格式
3. 使用本系统进行分析

### Q6: 批量处理多个文件
**示例脚本**：
```python
import os
from glob import glob
from main import RockDiscontinuityAnalyzer

# 获取所有点云文件
files = glob("data/*.ply")

# 创建分析器
analyzer = RockDiscontinuityAnalyzer("config.json")

# 批量处理
for file in files:
    output_dir = f"output/{os.path.basename(file).split('.')[0]}"
    analyzer.run_analysis(file, output_dir)
```

## 技术支持

如遇到问题，请：
1. 检查日志文件中的错误信息
2. 确认输入数据格式正确
3. 验证配置参数合理
4. 参考示例数据和配置

## 更新日志

- v1.0.0 - 初始版本，基础功能实现
- 支持多种点云格式
- 实现DBSCAN聚类检测
- 添加立体投影和KDE分析
- 完成参数计算模块

---

本文档最后更新：2025-01-03