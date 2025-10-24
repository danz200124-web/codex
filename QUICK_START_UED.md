# UED模型快速使用指南

## 🚀 5分钟快速上手

### 第一步: 导入模块

```python
# 方法1: 从检测结果生成DFN
from main import RockDiscontinuityAnalyzer
from parameter_calculation.ued_statistics import UEDModelParameters
from parameter_calculation.dfn_generator import DFNGenerator

# 方法2: 直接使用预定义参数
from parameter_calculation.dfn_generator import DFNGenerator
import numpy as np
```

### 第二步: 选择使用方式

#### 🎯 方式A: 从点云分析结果生成(推荐)

```python
# 1. 运行常规岩体分析
analyzer = RockDiscontinuityAnalyzer(config_file='config.json')
analyzer.run_analysis('examples/sample_data/zzm.ply', 'output/')

# 2. 从分析结果估计UED参数
ued_params = UEDModelParameters.estimate_from_discontinuities(
    analyzer.discontinuity_sets,
    use_ellipse=True  # 使用椭圆模型
)

# 3. 生成DFN
generator = DFNGenerator(
    domain_size=[5, 5, 5],      # 5m×5m×5m域
    ued_params=ued_params,
    density=50                   # 50个/m³
)

fractures = generator.generate(seed=42)
generator.export_to_ply('output/my_dfn.ply')
print(f"生成了 {len(fractures)} 个裂隙!")
```

#### 🎯 方式B: 使用自定义参数(快速测试)

```python
# 直接定义参数(基于已知地质条件)
ued_params = {
    'orientation': {
        'mean_orientation': {
            'dip_direction': 90,    # 东向
            'dip': 45               # 45度倾角
        },
        'kappa': 20                 # 较集中
    },
    'rotation_angle': {
        'mu': np.radians(15),       # 平均旋转15度
        'kappa': 10
    },
    'major_axis_length': {
        'shape': 3.0,
        'scale': 0.1                # 平均~0.3m
    },
    'axes_ratio': {
        'mean': 0.5,                # 椭圆度0.5
        'std': 0.2
    }
}

# 生成
generator = DFNGenerator([3,3,3], ued_params, density=100)
fractures = generator.generate()
generator.visualize()  # 3D可视化
```

### 第三步: 获取统计信息

```python
# 查看统计
stats = generator.get_statistics()

print(f"裂隙数量: {stats['n_fractures']}")
print(f"密度: {stats['density']:.1f} 个/m³")
print(f"平均长轴: {stats['major_axis']['mean']:.3f} m")
print(f"平均短长轴比: {stats['axes_ratio']['mean']:.3f}")
print(f"平均旋转角: {stats['rotation_angle']['mean_deg']:.1f}°")
```

### 第四步: 导出和应用

```python
# 导出为PLY格式(可用CloudCompare/MeshLab查看)
generator.export_to_ply('output/my_fracture_network.ply')

# 获取裂隙数据用于后续分析
for i, fracture in enumerate(fractures[:5]):  # 查看前5个
    print(f"\n裂隙 {i+1}:")
    print(f"  中心: {fracture['center']}")
    print(f"  倾向/倾角: {fracture['orientation']['dip_direction']:.1f}°/{fracture['orientation']['dip']:.1f}°")
    print(f"  长轴: {fracture['major_axis_length']:.3f} m")
    print(f"  短长轴比: {fracture['axes_ratio']:.3f}")
```

---

## 🎨 常用案例

### 案例1: 对比圆盘 vs 椭圆模型

```python
# 圆盘模型
circular_params = {
    'orientation': {'mean_orientation': {'dip_direction': 90, 'dip': 30}, 'kappa': 15},
    'axes_ratio': {'mean': 1.0, 'std': 0.0},  # 圆形!
    'major_axis_length': {'shape': 3, 'scale': 0.08}
}

# 椭圆模型
elliptical_params = {
    'orientation': {'mean_orientation': {'dip_direction': 90, 'dip': 30}, 'kappa': 15},
    'axes_ratio': {'mean': 0.5, 'std': 0.2},  # 椭圆!
    'rotation_angle': {'mu': 0.3, 'kappa': 10},
    'major_axis_length': {'shape': 3, 'scale': 0.08}
}

# 生成对比
gen_c = DFNGenerator([2,2,2], circular_params, density=50)
gen_e = DFNGenerator([2,2,2], elliptical_params, density=50)

gen_c.generate(seed=1).export_to_ply('circular.ply')
gen_e.generate(seed=1).export_to_ply('elliptical.ply')
```

### 案例2: 椭圆拟合单个裂隙

```python
from parameter_calculation.ellipse_fitting import EllipseFitter

# 假设你有一个裂隙的点云
points = your_discontinuity_points  # Nx3数组

# 拟合椭圆
ellipse = EllipseFitter.fit(points)

print(f"长轴: {ellipse['major_axis_length']:.2f} m")
print(f"短轴: {ellipse['minor_axis_length']:.2f} m")
print(f"短长轴比: {ellipse['axes_ratio']:.3f}")
print(f"旋转角: {np.degrees(ellipse['angle']):.1f}°")
```

### 案例3: 计算旋转角统计

```python
from parameter_calculation.rotation_angle import RotationAngleCalculator

# 为多个不连续面计算旋转角
rotation_angles = []
for disc in discontinuity_sets:
    angle = RotationAngleCalculator.calculate_from_points(disc)
    if angle is not None:
        rotation_angles.append(angle)

# 拟合Von Mises分布
from parameter_calculation.ued_statistics import VonMisesDistribution
vm_params = VonMisesDistribution.fit(rotation_angles)

print(f"平均旋转角: {vm_params['mu_deg']:.1f}°")
print(f"集中度: {vm_params['kappa']:.2f}")
```

---

## 📊 参数含义速查表

| 参数 | 含义 | 典型范围 | 说明 |
|-----|------|---------|------|
| `dip_direction` | 倾向 | 0-360° | 裂隙面最大坡度线的水平方位角 |
| `dip` | 倾角 | 0-90° | 裂隙面与水平面夹角 |
| `kappa` (Fisher) | 集中度 | 0-100+ | 越大越集中,<5分散,>20很集中 |
| `rotation_angle` | 旋转角 | -90°~90° | 长轴相对最大坡度线的旋转 |
| `kappa` (Von Mises) | 集中度 | 0-20+ | 旋转角的集中程度 |
| `major_axis_length` | 长轴长度 | 0.1-10m | 椭圆长轴(取决于岩体规模) |
| `axes_ratio` | 短长轴比 | 0-1 | 0.5表示短轴是长轴的一半 |
| `density` | 3D密度 | 10-200个/m³ | 单位体积内裂隙数量 |

---

## ⚙️ 常见问题

### Q1: 如何选择密度参数?
**A**: 基于现场测量的1D密度(kl),使用公式: `density = 4*kl/(π*E(D²))*correction_factor`
或直接从现场观测估计。

### Q2: 椭圆拟合失败怎么办?
**A**:
1. 检查点数是否≥5
2. 尝试`fit_minimum_bounding_ellipse()`方法
3. 检查点云是否近似平面

### Q3: 如何可视化生成的DFN?
**A**:
```python
# 方法1: 代码内可视化
generator.visualize(show_domain=True)

# 方法2: 导出后用专业软件查看
generator.export_to_ply('output.ply')
# 使用CloudCompare, MeshLab, ParaView等打开
```

### Q4: 参数单位是什么?
**A**:
- 角度: **度**(°) 或弧度(rad) - 函数文档会标明
- 长度: **米**(m)
- 密度: **个/立方米**(个/m³)

---

## 🔗 相关资源

- **完整文档**: `docs/UED_MODEL_README.md`
- **实现总结**: `UED_IMPLEMENTATION_SUMMARY.md`
- **示例程序**: `examples/ued_model_demo.py`
- **测试脚本**: `test_ued.py`

---

**提示**: 第一次使用建议先运行 `examples/ued_model_demo.py` 查看完整示例!

```bash
python examples/ued_model_demo.py
```

---

最后更新: 2025-10-22
