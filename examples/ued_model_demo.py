"""
UED模型示例 - 椭圆盘裂隙网络生成
演示如何使用UED模型生成离散裂隙网络(DFN)
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import numpy as np
import logging
from parameter_calculation.dfn_generator import DFNGenerator
from parameter_calculation.ued_statistics import UEDModelParameters
import json

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def example_1_generate_dfn_with_custom_params():
    """
    示例1: 使用自定义参数生成DFN
    """
    print("="*60)
    print("示例1: 使用自定义UED参数生成离散裂隙网络")
    print("="*60)

    # 定义UED模型参数(基于文献中的岩坡案例)
    ued_params = {
        # 产状 - Fisher分布
        'orientation': {
            'mean_orientation': {
                'dip_direction': 90,   # 倾向90度(东向)
                'dip': 33               # 倾角33度
            },
            'kappa': 14.7,             # 集中度参数
            'R': 0.95,
            'N': 90
        },

        # 旋转角 - Von Mises分布(两组)
        'rotation_angle': {
            'mu': np.radians(17),      # 均值旋转角17度
            'mu_deg': 17,
            'kappa': 10.08,            # 集中度参数
            'R': 0.939
        },

        # 长轴长度 - Gamma分布
        'major_axis_length': {
            'shape': 3.62,             # 形状参数α
            'scale': 1/15.41,          # 尺度参数β
            'mean': 0.235,
            'std': 0.123
        },

        # 短长轴比 - 正态分布
        'axes_ratio': {
            'mean': 0.4686,
            'std': 0.1915
        }
    }

    # 定义域尺寸(米)
    domain_size = [3, 3, 3]

    # 定义3D密度(个/m³)
    density = 52  # 根据文献

    # 创建DFN生成器
    generator = DFNGenerator(
        domain_size=domain_size,
        ued_params=ued_params,
        density=density
    )

    # 生成DFN
    fractures = generator.generate(seed=42)

    # 获取统计信息
    stats = generator.get_statistics()
    print("\nDFN统计信息:")
    print(json.dumps(stats, indent=2, ensure_ascii=False))

    # 导出到文件
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    generator.export_to_ply(os.path.join(output_dir, "dfn_ued_model.ply"))

    # 可视化(可选,需要显示器)
    try:
        generator.visualize(show_domain=True)
    except:
        print("\n提示: 可视化需要显示器环境")

    print(f"\n✓ 成功生成 {len(fractures)} 个椭圆形裂隙")
    print(f"✓ DFN已保存到: {output_dir}/dfn_ued_model.ply")


def example_2_compare_circular_vs_elliptical():
    """
    示例2: 对比圆盘模型和椭圆盘模型
    """
    print("\n" + "="*60)
    print("示例2: 对比圆盘模型 vs 椭圆盘模型")
    print("="*60)

    # 相同的产状参数
    common_params = {
        'orientation': {
            'mean_orientation': {'dip_direction': 90, 'dip': 33},
            'kappa': 14.7,
            'R': 0.95,
            'N': 90
        }
    }

    domain_size = [2, 2, 2]
    n_fractures = 50

    # 1. 圆盘模型(axes_ratio = 1.0)
    circular_params = common_params.copy()
    circular_params['major_axis_length'] = {'shape': 3.62, 'scale': 1/15.41}
    circular_params['axes_ratio'] = {'mean': 1.0, 'std': 0.0}  # 圆形
    circular_params['rotation_angle'] = {'mu': 0, 'kappa': 0, 'R': 0}  # 无旋转

    generator_circular = DFNGenerator(domain_size, circular_params)
    fractures_circular = generator_circular.generate(n_fractures=n_fractures, seed=42)

    # 2. 椭圆盘模型
    elliptical_params = common_params.copy()
    elliptical_params['major_axis_length'] = {'shape': 3.62, 'scale': 1/15.41}
    elliptical_params['axes_ratio'] = {'mean': 0.47, 'std': 0.19}  # 椭圆
    elliptical_params['rotation_angle'] = {'mu': np.radians(17), 'kappa': 10.0, 'R': 0.94}

    generator_elliptical = DFNGenerator(domain_size, elliptical_params)
    fractures_elliptical = generator_elliptical.generate(n_fractures=n_fractures, seed=42)

    # 对比统计
    stats_circular = generator_circular.get_statistics()
    stats_elliptical = generator_elliptical.get_statistics()

    print("\n圆盘模型统计:")
    print(f"  平均长轴: {stats_circular['major_axis']['mean']:.3f} m")
    print(f"  平均短长轴比: {stats_circular['axes_ratio']['mean']:.3f}")

    print("\n椭圆盘模型统计:")
    print(f"  平均长轴: {stats_elliptical['major_axis']['mean']:.3f} m")
    print(f"  平均短长轴比: {stats_elliptical['axes_ratio']['mean']:.3f}")
    print(f"  平均旋转角: {stats_elliptical['rotation_angle']['mean_deg']:.1f}°")

    # 导出对比
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    generator_circular.export_to_ply(os.path.join(output_dir, "dfn_circular.ply"))
    generator_elliptical.export_to_ply(os.path.join(output_dir, "dfn_elliptical.ply"))

    print(f"\n✓ 对比模型已保存到: {output_dir}/")


def example_3_simple_dfn():
    """
    示例3: 简单DFN生成(使用默认参数)
    """
    print("\n" + "="*60)
    print("示例3: 使用默认参数快速生成DFN")
    print("="*60)

    # 最简参数(仅指定产状)
    ued_params = {
        'orientation': {
            'mean_orientation': {'dip_direction': 120, 'dip': 45},
            'kappa': 20,
            'R': 0.95,
            'N': 50
        }
    }

    # 生成DFN
    generator = DFNGenerator(
        domain_size=[1, 1, 1],
        ued_params=ued_params,
        density=100
    )

    fractures = generator.generate(seed=123)
    stats = generator.get_statistics()

    print(f"\n✓ 生成 {stats['n_fractures']} 个裂隙")
    print(f"  密度: {stats['density']:.1f} 个/m³")
    print(f"  平均长轴: {stats['major_axis']['mean']:.3f} m")

    # 导出
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    generator.export_to_ply(os.path.join(output_dir, "dfn_simple.ply"))


def example_4_test_ellipse_fitting():
    """
    示例4: 测试椭圆拟合功能
    """
    print("\n" + "="*60)
    print("示例4: 测试椭圆拟合算法")
    print("="*60)

    from parameter_calculation.ellipse_fitting import EllipseFitter

    # 生成测试椭圆点
    a, b = 2.0, 1.0  # 半长轴, 半短轴
    angle = np.radians(30)  # 旋转30度
    n_points = 50

    theta = np.linspace(0, 2*np.pi, n_points)
    x = a * np.cos(theta)
    y = b * np.sin(theta)

    # 旋转
    x_rot = x * np.cos(angle) - y * np.sin(angle)
    y_rot = x * np.sin(angle) + y * np.cos(angle)

    # 添加噪声
    noise = 0.05
    x_rot += np.random.normal(0, noise, n_points)
    y_rot += np.random.normal(0, noise, n_points)

    points = np.column_stack([x_rot, y_rot])

    # 拟合椭圆
    ellipse_params = EllipseFitter.fit(points)

    if ellipse_params:
        print("\n拟合结果:")
        print(f"  真实长半轴: {a:.3f} m,  拟合: {ellipse_params['semi_major']:.3f} m")
        print(f"  真实短半轴: {b:.3f} m,  拟合: {ellipse_params['semi_minor']:.3f} m")
        print(f"  真实角度: {np.degrees(angle):.1f}°,  拟合: {np.degrees(ellipse_params['angle']):.1f}°")
        print(f"  真实短长轴比: {b/a:.3f},  拟合: {ellipse_params['axes_ratio']:.3f}")

        # 计算误差
        error_major = abs(ellipse_params['semi_major'] - a) / a * 100
        error_minor = abs(ellipse_params['semi_minor'] - b) / b * 100
        print(f"\n  长轴误差: {error_major:.2f}%")
        print(f"  短轴误差: {error_minor:.2f}%")

        if error_major < 10 and error_minor < 10:
            print("\n✓ 椭圆拟合测试通过!")
        else:
            print("\n⚠ 椭圆拟合误差较大(可能是噪声影响)")
    else:
        print("\n✗ 椭圆拟合失败")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("UED模型(通用椭圆盘)示例程序")
    print("Universal Elliptical Disc Model for Rock Fractures")
    print("="*60)

    # 运行所有示例
    try:
        example_4_test_ellipse_fitting()
        example_3_simple_dfn()
        example_2_compare_circular_vs_elliptical()
        example_1_generate_dfn_with_custom_params()

        print("\n" + "="*60)
        print("所有示例运行完成!")
        print("="*60)

    except Exception as e:
        logger.error(f"运行出错: {e}", exc_info=True)
        print(f"\n✗ 错误: {e}")
        print("请检查依赖是否安装: pip install -r requirements.txt")
