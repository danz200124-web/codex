# UED模型实现文档

## 概述

本项目已成功实现**通用椭圆盘(UED, Universal Elliptical Disc)模型**,用于更准确地表征天然岩体裂隙。该实现基于 Zheng et al. (2022) 的论文 "A universal elliptical disc (UED) model to represent natural rock fractures"。

## 主要改进

相比传统的圆盘模型,UED模型具有以下优势:

- **更高精度**: 椭圆模型比圆盘模型准确度提升 **16-20%**
- **完整参数**: 包含长轴长度、短长轴比、旋转角等完整几何参数
- **适用范围广**: 适用于各种形状的天然裂隙,尤其是狭长型裂隙

## 新增模块

### 1. 椭圆拟合模块 (`ellipse_fitting.py`)

实现椭圆参数估计算法:
- 基于代数距离最小化的直接最小二乘法
- 最小外接椭圆拟合(PCA方法)
- 支持2D/3D点云自动投影

**使用示例:**
```python
from parameter_calculation.ellipse_fitting import EllipseFitter

# 拟合椭圆
ellipse_params = EllipseFitter.fit(points)
# 返回: {'center', 'semi_major', 'semi_minor', 'angle', 'axes_ratio'}
```

### 2. 旋转角计算模块 (`rotation_angle.py`)

计算裂隙长轴相对于最大坡度线的旋转角:
- 旋转角定义: 最大坡度线到长轴方向的夹角
- 范围: [-π/2, π/2]
- 支持圆形统计分析

**使用示例:**
```python
from parameter_calculation.rotation_angle import RotationAngleCalculator

rotation_angle = RotationAngleCalculator.calculate_from_points(discontinuity_set)
```

### 3. UED统计分布模块 (`ued_statistics.py`)

实现UED模型的统计分布:
- **Fisher分布**: 用于裂隙产状
- **Von Mises分布**: 用于旋转角
- **Gamma分布**: 用于长轴长度
- **正态分布**: 用于短长轴比

**使用示例:**
```python
from parameter_calculation.ued_statistics import UEDModelParameters

# 从检测到的裂隙估计UED参数
ued_params = UEDModelParameters.estimate_from_discontinuities(
    discontinuity_sets,
    use_ellipse=True
)
```

### 4. DFN生成器 (`dfn_generator.py`)

基于蒙特卡洛模拟生成离散裂隙网络(DFN):
- 支持泊松过程位置生成
- 基于Fisher/Von Mises/Gamma/Normal分布采样
- 生成3D椭圆网格
- 支持可视化和导出

**使用示例:**
```python
from parameter_calculation.dfn_generator import DFNGenerator

# 创建生成器
generator = DFNGenerator(
    domain_size=[3, 3, 3],  # 3m x 3m x 3m
    ued_params=ued_params,
    density=52  # 52个/m³
)

# 生成DFN
fractures = generator.generate(seed=42)

# 可视化
generator.visualize(show_domain=True)

# 导出
generator.export_to_ply('output/dfn.ply')
```

### 5. 扩展的迹线分析 (`trace_analysis.py`)

原有模块已扩展支持椭圆参数计算:

```python
from parameter_calculation.trace_analysis import TraceAnalyzer

# 分析迹线(启用椭圆模型)
trace_params = TraceAnalyzer.analyze(discontinuity_set, use_ellipse=True)

# trace_params包含:
# - 'exposed_length': 暴露长度
# - 'disc_diameter': 等效圆盘直径
# - 'ellipse': 椭圆参数(如果use_ellipse=True)
#   - 'major_axis_length': 长轴长度
#   - 'minor_axis_length': 短轴长度
#   - 'axes_ratio': 短长轴比
#   - 'angle': 长轴旋转角
```

## 运行示例

我们提供了完整的示例程序 `examples/ued_model_demo.py`:

```bash
cd /Users/a1-6/rock_discontinuity_analysis
python examples/ued_model_demo.py
```

示例包含:
1. **示例1**: 使用文献参数生成DFN
2. **示例2**: 对比圆盘模型 vs 椭圆盘模型
3. **示例3**: 快速生成简单DFN
4. **示例4**: 测试椭圆拟合算法

## UED模型参数说明

完整的UED模型参数包括:

```python
ued_params = {
    # 1. 中心位置 - 泊松分布(自动)

    # 2. 产状 - Fisher分布
    'orientation': {
        'mean_orientation': {
            'dip_direction': 90,   # 平均倾向(度)
            'dip': 33              # 平均倾角(度)
        },
        'kappa': 14.7              # 集中度参数(越大越集中)
    },

    # 3. 旋转角 - Von Mises分布
    'rotation_angle': {
        'mu': 0.3,                 # 平均旋转角(弧度)
        'kappa': 10.0              # 集中度参数
    },

    # 4. 长轴长度 - Gamma分布
    'major_axis_length': {
        'shape': 3.62,             # 形状参数α
        'scale': 0.065             # 尺度参数β
    },

    # 5. 短长轴比 - 正态分布(截断到[0,1])
    'axes_ratio': {
        'mean': 0.47,              # 平均短长轴比
        'std': 0.19                # 标准差
    }
}
```

## 与现有流程集成

UED模型可以无缝集成到现有的岩体不连续面分析流程中:

```python
from main import RockDiscontinuityAnalyzer
from parameter_calculation.trace_analysis import TraceAnalyzer
from parameter_calculation.ued_statistics import UEDModelParameters
from parameter_calculation.dfn_generator import DFNGenerator

# 1. 常规分析流程
analyzer = RockDiscontinuityAnalyzer(config_file='config.json')
analyzer.load_point_cloud('data/rock_mass.ply')
analyzer.preprocess()
analyzer.estimate_normals()
analyzer.detect_discontinuity_sets()

# 2. 使用椭圆模型计算参数
for disc_set in analyzer.discontinuity_sets:
    trace_params = TraceAnalyzer.analyze(disc_set, use_ellipse=True)
    disc_set['trace_params'] = trace_params

# 3. 估计UED模型参数
ued_params = UEDModelParameters.estimate_from_discontinuities(
    analyzer.discontinuity_sets,
    use_ellipse=True
)

# 4. 生成DFN用于进一步分析
generator = DFNGenerator(
    domain_size=[10, 10, 10],
    ued_params=ued_params,
    density=50
)
fractures = generator.generate()
generator.export_to_ply('output/dfn_model.ply')
```

## 应用场景

UED模型适用于:

1. **边坡稳定性分析**: 更准确的裂隙网络模型提高块体稳定性评估精度
2. **渗流分析**: 椭圆形裂隙更真实地反映渗流通道特征
3. **岩体工程设计**: 隧道、地下工程的围岩稳定性评价
4. **地质建模**: 构建高精度的离散裂隙网络模型

## 技术特点

- **数学严格性**: 基于Fisher分布、Von Mises分布等经典统计理论
- **计算效率**: 使用优化的数值算法,支持大规模DFN生成
- **可视化支持**: 集成Open3D实现3D可视化
- **扩展性强**: 模块化设计,易于集成和扩展

## 参考文献

Zheng, J., Guo, J., Wang, J., Sun, H., Deng, J., & Lv, Q. (2022). A universal elliptical disc (UED) model to represent natural rock fractures. *International Journal of Mining Science and Technology*, 32(2), 261-270.

## 下一步工作

建议的改进方向:
1. 实现基于UED模型的3D密度估计公式
2. 开发裂隙聚类算法(耦合产状和旋转角)
3. 增强可视化模块支持椭圆形裂隙显示
4. 实现精度评估指标(ARI - Accuracy Representation Index)

---

**实现日期**: 2025-10-22
**实现状态**: ✅ 核心功能已完成并测试
