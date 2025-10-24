"""
简单UED功能测试
"""
import sys
import os

# 添加src到路径
src_path = os.path.join(os.path.dirname(__file__), 'src')
sys.path.insert(0, src_path)

import numpy as np

print("="*60)
print("UED模型功能测试")
print("="*60)

# 测试1: 椭圆拟合
print("\n[测试1] 椭圆拟合算法")
try:
    from parameter_calculation.ellipse_fitting import EllipseFitter

    a, b = 2.0, 1.0  # 半长轴, 半短轴
    angle = np.radians(30)
    n_points = 50

    theta = np.linspace(0, 2*np.pi, n_points)
    x = a * np.cos(theta)
    y = b * np.sin(theta)

    x_rot = x * np.cos(angle) - y * np.sin(angle)
    y_rot = x * np.sin(angle) + y * np.cos(angle)

    points = np.column_stack([x_rot, y_rot])
    ellipse = EllipseFitter.fit(points)

    if ellipse:
        print(f"  真实: a={a:.2f}, b={b:.2f}, angle={np.degrees(angle):.1f}°")
        print(f"  拟合: a={ellipse['semi_major']:.2f}, b={ellipse['semi_minor']:.2f}, angle={np.degrees(ellipse['angle']):.1f}°")
        print(f"  短长轴比: {ellipse['axes_ratio']:.3f} (真实: {b/a:.3f})")
        print("  ✓ 椭圆拟合成功")
    else:
        print("  ✗ 椭圆拟合失败")
except Exception as e:
    print(f"  ✗ 椭圆拟合失败: {e}")

# 测试2: 统计分布
print("\n[测试2] 统计分布模块")
try:
    from parameter_calculation.ued_statistics import (
        FisherDistribution,
        VonMisesDistribution,
        SizeDistributions,
    )

    # Fisher分布测试
    orientations = [
        {'dip_direction': 90, 'dip': 30},
        {'dip_direction': 95, 'dip': 35},
        {'dip_direction': 85, 'dip': 28}
    ]
    fisher_params = FisherDistribution.fit(orientations)
    print(f"  Fisher参数: kappa={fisher_params['kappa']:.2f}, R_bar={fisher_params['R_bar']:.3f}")

    # Von Mises分布测试
    angles = np.radians([10, 15, 12, 18, 8])
    vm_params = VonMisesDistribution.fit(angles)
    print(f"  Von Mises参数: mu={vm_params['mu_deg']:.1f}°, kappa={vm_params['kappa']:.2f}")

    axes_ratio_samples = np.random.beta(2.5, 4.0, size=200)
    beta_params = SizeDistributions.fit_beta(axes_ratio_samples)
    if beta_params:
        print(f"  Beta分布: alpha={beta_params['alpha']:.2f}, beta={beta_params['beta']:.2f}")

    print("  ✓ 统计分布测试通过")
except Exception as e:
    print(f"  ✗ 统计分布测试失败: {e}")

# 测试3: DFN生成(小规模)
print("\n[测试3] DFN生成器(小规模)")
try:
    from parameter_calculation.dfn_generator import DFNGenerator

    ued_params = {
        'orientation': {
            'mean_orientation': {'dip_direction': 90, 'dip': 30},
            'kappa': 20,
            'R': 0.95,
            'N': 10
        }
    }

    generator = DFNGenerator(
        domain_size=[1, 1, 1],
        ued_params=ued_params,
        density=10
    )

    fractures = generator.generate(seed=42)
    stats = generator.get_statistics()

    print(f"  生成裂隙数: {stats['n_fractures']}")
    print(f"  密度: {stats['density']:.1f} 个/m³")
    print(f"  平均长轴: {stats['major_axis']['mean']:.3f} m")
    print(f"  平均短长轴比: {stats['axes_ratio']['mean']:.3f}")

    # 导出测试
    os.makedirs('output', exist_ok=True)
    generator.export_to_ply('output/test_dfn.ply')
    print("  ✓ DFN生成和导出成功")

except Exception as e:
    print(f"  ✗ DFN生成失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("测试完成!")
print("="*60)
