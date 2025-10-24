"""
离散裂隙网络(DFN)生成器
基于UED模型使用蒙特卡洛模拟生成3D裂隙网络
"""

import numpy as np
import open3d as o3d
import logging
from .ued_statistics import FisherDistribution, VonMisesDistribution, SizeDistributions

logger = logging.getLogger(__name__)


class DFNGenerator:
    """离散裂隙网络生成器"""

    def __init__(self, domain_size, ued_params, density=None):
        """
        初始化DFN生成器

        参数:
            domain_size: 域尺寸 [x_size, y_size, z_size]
            ued_params: UED模型参数字典
            density: 3D密度(个/m³),如果为None则根据ued_params推断
        """
        self.domain_size = np.array(domain_size)
        self.ued_params = ued_params
        self.density = density
        self.fractures = []

    def generate(self, n_fractures=None, seed=None):
        """
        生成离散裂隙网络

        参数:
            n_fractures: 生成裂隙数量,如果为None则根据密度计算
            seed: 随机种子

        返回:
            fractures: 裂隙列表
        """
        if seed is not None:
            np.random.seed(seed)

        # 计算生成数量
        if n_fractures is None:
            if self.density is None:
                raise ValueError("必须指定n_fractures或density")
            volume = np.prod(self.domain_size)
            n_fractures = int(self.density * volume)

        logger.info(f"开始生成 {n_fractures} 个裂隙...")

        self.fractures = []
        for i in range(n_fractures):
            fracture = self._generate_single_fracture()
            if fracture is not None:
                self.fractures.append(fracture)

        logger.info(f"成功生成 {len(self.fractures)} 个裂隙")
        return self.fractures

    def _generate_single_fracture(self):
        """生成单个裂隙"""
        try:
            # 1. 生成中心点(泊松分布)
            center = self._generate_center()

            # 2. 生成产状(Fisher分布)
            orientation = self._generate_orientation()

            # 3. 生成旋转角(Von Mises分布)
            rotation_angle = self._generate_rotation_angle()

            # 4. 生成长轴长度(Gamma分布)
            major_axis_length = self._generate_major_axis_length()

            # 5. 生成短长轴比(正态分布)
            axes_ratio = self._generate_axes_ratio()

            # 计算短轴长度
            minor_axis_length = major_axis_length * axes_ratio

            # 构造裂隙
            fracture = {
                'center': center,
                'orientation': orientation,
                'rotation_angle': rotation_angle,
                'major_axis_length': major_axis_length,
                'minor_axis_length': minor_axis_length,
                'axes_ratio': axes_ratio
            }

            # 生成椭圆网格
            fracture['mesh'] = self._create_ellipse_mesh(fracture)

            return fracture

        except Exception as e:
            logger.warning(f"生成裂隙失败: {e}")
            return None

    def _generate_center(self):
        """生成裂隙中心点(均匀分布)"""
        return np.random.uniform([0, 0, 0], self.domain_size)

    def _generate_orientation(self):
        """生成产状(Fisher分布)"""
        if 'orientation' not in self.ued_params:
            # 默认: 随机均匀分布
            dip_direction = np.random.uniform(0, 360)
            dip = np.degrees(np.arccos(np.random.uniform(0, 1)))
            return {'dip_direction': dip_direction, 'dip': dip}

        params = self.ued_params['orientation']
        orientations = FisherDistribution.sample(params, n_samples=1)
        return orientations[0]

    def _generate_rotation_angle(self):
        """生成旋转角(Von Mises分布)"""
        if 'rotation_angle' not in self.ued_params:
            # 默认: 均匀分布[-π/2, π/2]
            return np.random.uniform(-np.pi/2, np.pi/2)

        params = self.ued_params['rotation_angle']
        angles = VonMisesDistribution.sample(params, n_samples=1)
        return angles[0]

    def _generate_major_axis_length(self):
        """生成长轴长度(Gamma分布)"""
        if 'major_axis_length' not in self.ued_params:
            # 默认: 使用对数正态分布
            return np.random.lognormal(mean=-1, sigma=0.5)

        params = self.ued_params['major_axis_length']
        lengths = SizeDistributions.sample_gamma(params, n_samples=1)
        return lengths[0]

    def _generate_axes_ratio(self):
        """生成短长轴比(遵循UED模型的有界分布)"""
        if 'axes_ratio' not in self.ued_params:
            # 默认: 均值0.5
            return np.clip(np.random.normal(0.5, 0.15), 0.1, 1.0)

        params = self.ued_params['axes_ratio']
        distribution = params.get('distribution', 'truncated_normal')

        if distribution == 'beta':
            ratios = SizeDistributions.sample_beta(params, n_samples=1)
        else:
            ratios = SizeDistributions.sample_normal(params, n_samples=1)

        ratio = float(ratios[0])
        return float(np.clip(ratio, 0.05, 1.0))

    def _create_ellipse_mesh(self, fracture, n_segments=32):
        """
        创建椭圆网格

        参数:
            fracture: 裂隙参数字典
            n_segments: 椭圆周向分段数

        返回:
            mesh: Open3D三角网格
        """
        center = fracture['center']
        orientation = fracture['orientation']
        rotation_angle = fracture['rotation_angle']
        a = fracture['major_axis_length'] / 2  # 半长轴
        b = fracture['minor_axis_length'] / 2  # 半短轴

        # 在局部坐标系生成椭圆点
        theta = np.linspace(0, 2*np.pi, n_segments, endpoint=False)
        x_local = a * np.cos(theta)
        y_local = b * np.sin(theta)
        z_local = np.zeros_like(theta)

        vertices = np.column_stack([x_local, y_local, z_local])

        # 添加中心点
        vertices = np.vstack([[0, 0, 0], vertices])

        # 旋转到全局坐标系
        vertices_global = self._transform_to_global(
            vertices, orientation, rotation_angle
        )

        # 平移到中心
        vertices_global += center

        # 创建三角形(扇形)
        triangles = []
        for i in range(1, n_segments):
            triangles.append([0, i, i+1])
        triangles.append([0, n_segments, 1])  # 闭合

        # 创建Open3D网格
        mesh = o3d.geometry.TriangleMesh()
        mesh.vertices = o3d.utility.Vector3dVector(vertices_global)
        mesh.triangles = o3d.utility.Vector3iVector(triangles)
        mesh.compute_vertex_normals()

        return mesh

    def _transform_to_global(self, points, orientation, rotation_angle):
        """
        将局部坐标系点转换到全局坐标系

        参数:
            points: Nx3局部坐标
            orientation: 产状 {'dip_direction', 'dip'}
            rotation_angle: 长轴旋转角

        返回:
            transformed: 全局坐标
        """
        # 转换角度为弧度
        dip_dir_rad = np.radians(orientation['dip_direction'])
        dip_rad = np.radians(orientation['dip'])

        # 1. 绕z轴旋转rotation_angle(长轴旋转)
        R1 = np.array([
            [np.cos(rotation_angle), -np.sin(rotation_angle), 0],
            [np.sin(rotation_angle), np.cos(rotation_angle), 0],
            [0, 0, 1]
        ])

        # 2. 绕y轴旋转dip(倾角)
        R2 = np.array([
            [np.cos(dip_rad), 0, np.sin(dip_rad)],
            [0, 1, 0],
            [-np.sin(dip_rad), 0, np.cos(dip_rad)]
        ])

        # 3. 绕z轴旋转dip_direction(倾向)
        R3 = np.array([
            [np.cos(dip_dir_rad), -np.sin(dip_dir_rad), 0],
            [np.sin(dip_dir_rad), np.cos(dip_dir_rad), 0],
            [0, 0, 1]
        ])

        # 组合旋转: R = R3 * R2 * R1
        R = R3 @ R2 @ R1

        # 应用旋转
        transformed = points @ R.T

        return transformed

    def export_to_ply(self, output_path):
        """
        导出DFN到PLY文件

        参数:
            output_path: 输出文件路径
        """
        if len(self.fractures) == 0:
            logger.warning("没有裂隙可导出")
            return

        # 合并所有网格
        combined_mesh = o3d.geometry.TriangleMesh()

        for fracture in self.fractures:
            if 'mesh' in fracture:
                combined_mesh += fracture['mesh']

        # 保存
        o3d.io.write_triangle_mesh(str(output_path), combined_mesh)
        logger.info(f"DFN已导出到: {output_path}")

    def visualize(self, show_domain=True):
        """
        可视化DFN

        参数:
            show_domain: 是否显示域边界框
        """
        geometries = []

        # 添加裂隙网格
        for i, fracture in enumerate(self.fractures):
            if 'mesh' in fracture:
                mesh = fracture['mesh']
                # 随机着色
                color = np.random.rand(3)
                mesh.paint_uniform_color(color)
                geometries.append(mesh)

        # 添加域边界框
        if show_domain:
            bbox_points = np.array([
                [0, 0, 0],
                [self.domain_size[0], 0, 0],
                [self.domain_size[0], self.domain_size[1], 0],
                [0, self.domain_size[1], 0],
                [0, 0, self.domain_size[2]],
                [self.domain_size[0], 0, self.domain_size[2]],
                [self.domain_size[0], self.domain_size[1], self.domain_size[2]],
                [0, self.domain_size[1], self.domain_size[2]]
            ])

            bbox_lines = [
                [0, 1], [1, 2], [2, 3], [3, 0],  # 底面
                [4, 5], [5, 6], [6, 7], [7, 4],  # 顶面
                [0, 4], [1, 5], [2, 6], [3, 7]   # 竖边
            ]

            bbox_lineset = o3d.geometry.LineSet()
            bbox_lineset.points = o3d.utility.Vector3dVector(bbox_points)
            bbox_lineset.lines = o3d.utility.Vector2iVector(bbox_lines)
            bbox_lineset.paint_uniform_color([0, 0, 0])

            geometries.append(bbox_lineset)

        # 显示
        o3d.visualization.draw_geometries(
            geometries,
            window_name="Discrete Fracture Network (DFN)",
            width=1024,
            height=768
        )

    def get_statistics(self):
        """
        获取DFN统计信息

        返回:
            stats: 统计字典
        """
        if len(self.fractures) == 0:
            return None

        major_lengths = [f['major_axis_length'] for f in self.fractures]
        minor_lengths = [f['minor_axis_length'] for f in self.fractures]
        axes_ratios = [f['axes_ratio'] for f in self.fractures]
        rotation_angles = [f['rotation_angle'] for f in self.fractures]

        stats = {
            'n_fractures': len(self.fractures),
            'domain_volume': np.prod(self.domain_size),
            'density': len(self.fractures) / np.prod(self.domain_size),
            'major_axis': {
                'mean': np.mean(major_lengths),
                'std': np.std(major_lengths),
                'min': np.min(major_lengths),
                'max': np.max(major_lengths)
            },
            'minor_axis': {
                'mean': np.mean(minor_lengths),
                'std': np.std(minor_lengths),
                'min': np.min(minor_lengths),
                'max': np.max(minor_lengths)
            },
            'axes_ratio': {
                'mean': np.mean(axes_ratios),
                'std': np.std(axes_ratios)
            },
            'rotation_angle': {
                'mean_deg': np.degrees(np.mean(rotation_angles)),
                'std_deg': np.degrees(np.std(rotation_angles))
            }
        }

        return stats
