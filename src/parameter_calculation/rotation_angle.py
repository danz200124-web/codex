"""
旋转角计算模块
计算裂隙长轴相对于最大坡度线的旋转角
"""

import numpy as np
import logging
from .ellipse_fitting import EllipseFitter

logger = logging.getLogger(__name__)


class RotationAngleCalculator:
    """旋转角计算器"""

    @staticmethod
    def calculate(orientation, ellipse_params):
        """
        计算长轴旋转角

        旋转角定义: 最大坡度线方向到长轴方向的角度
        范围: [-π/2, π/2]
        正值: 逆时针旋转
        负值: 顺时针旋转

        参数:
            orientation: 产状字典 {'dip_direction': 倾向, 'dip': 倾角}
            ellipse_params: 椭圆参数字典 {'angle': 长轴在2D平面的角度}

        返回:
            rotation_angle: 旋转角(弧度)
        """
        if not orientation or not ellipse_params:
            return None

        try:
            ellipse_angle = ellipse_params.get('angle')
            if ellipse_angle is None:
                return None

            plane_frame = ellipse_params.get('plane_frame')

            if plane_frame is None:
                # 缺少平面坐标系时退化为原逻辑
                rotation_angle = RotationAngleCalculator._normalize_angle(
                    ellipse_angle
                )
                return rotation_angle

            normal = plane_frame['normal']
            normal = normal / np.linalg.norm(normal)

            orientation_normal = RotationAngleCalculator._orientation_to_normal(
                orientation
            )
            # 确保法向量方向一致
            if np.dot(normal, orientation_normal) < 0:
                normal = -normal

            # 旋转角定义: 最大坡度线到长轴方向的夹角 (Zheng et al., 2022)
            msl_direction = RotationAngleCalculator._get_max_slope_direction(
                orientation, normal
            )

            # 将椭圆长轴方向映射回3D平面
            major_dir = (np.cos(ellipse_angle) * plane_frame['u'] +
                         np.sin(ellipse_angle) * plane_frame['v'])
            major_dir = RotationAngleCalculator._project_vector_to_plane(
                major_dir, normal
            )

            if np.linalg.norm(major_dir) < 1e-8 or np.linalg.norm(msl_direction) < 1e-8:
                return None

            major_dir = major_dir / np.linalg.norm(major_dir)
            msl_direction = msl_direction / np.linalg.norm(msl_direction)

            rotation_angle = RotationAngleCalculator._angle_in_plane(
                msl_direction, major_dir, normal
            )

            # 归一化到 [-π/2, π/2]
            rotation_angle = RotationAngleCalculator._normalize_angle(rotation_angle)

            return rotation_angle

        except Exception as e:
            logger.error(f"旋转角计算失败: {e}")
            return None

    @staticmethod
    def calculate_from_points(discontinuity_set):
        """
        从不连续面点集直接计算旋转角

        参数:
            discontinuity_set: 不连续面数据字典,包含:
                - 'orientation': 产状
                - 'points': 点云
                - 'normal': 法向量

        返回:
            rotation_angle: 旋转角(弧度)
        """
        if 'orientation' not in discontinuity_set:
            logger.warning("缺少产状信息")
            return None

        if 'points' not in discontinuity_set:
            logger.warning("缺少点云数据")
            return None

        try:
            orientation = discontinuity_set['orientation']
            points = discontinuity_set['points']

            ellipse = EllipseFitter.fit(points)
            if ellipse is None:
                ellipse = EllipseFitter.fit_minimum_bounding_ellipse(points)

            if ellipse is None:
                logger.warning("无法拟合椭圆,旋转角计算跳过")
                return None

            rotation_angle = RotationAngleCalculator.calculate(
                orientation, ellipse
            )

            return rotation_angle

        except Exception as e:
            logger.error(f"旋转角计算失败: {e}")
            return None

    def _get_max_slope_direction(orientation, normal):
        """
        获取最大坡度线方向向量

        参数:
            orientation: 产状 {'dip_direction', 'dip'}
            normal: 法向量

        返回:
            msl_vector: 最大坡度线方向向量(3D)
        """
        dip_dir_rad = np.radians(orientation['dip_direction'])
        dip_rad = np.radians(orientation['dip'])

        # 倾向方向上的单位向量(水平投影)
        dip_dir_horizontal = np.array([
            np.sin(dip_dir_rad),
            np.cos(dip_dir_rad),
            0
        ])
        dip_dir_horizontal = dip_dir_horizontal / np.linalg.norm(dip_dir_horizontal)

        # 最大坡度线 = 在裂隙平面内沿倾向向下
        vertical = np.array([0, 0, 1])
        strike_dir = np.cross(normal, vertical)
        if np.linalg.norm(strike_dir) < 1e-8:
            strike_dir = np.array([1, 0, 0])
        strike_dir = strike_dir / np.linalg.norm(strike_dir)

        msl_vector = np.cross(strike_dir, normal)
        msl_vector = msl_vector / np.linalg.norm(msl_vector)

        # 确保方向与倾向一致
        if np.dot(msl_vector[:2], dip_dir_horizontal[:2]) < 0:
            msl_vector = -msl_vector

        # 倾角向下
        if msl_vector[2] > 0:
            msl_vector = -msl_vector

        return msl_vector

    def _angle_in_plane(v1, v2, normal):
        """
        计算在给定平面内两个向量的有向夹角

        参数:
            v1, v2: 平面内单位向量
            normal: 平面法向量(单位)
        """
        cross = np.cross(v1, v2)
        sin_term = np.dot(cross, normal)
        cos_term = np.dot(v1, v2)
        return np.arctan2(sin_term, cos_term)

    @staticmethod
    def _orientation_to_normal(orientation):
        """根据产状计算法向量"""
        dip_dir_rad = np.radians(orientation['dip_direction'])
        dip_rad = np.radians(orientation['dip'])
        normal = np.array([
            np.sin(dip_rad) * np.sin(dip_dir_rad),
            np.sin(dip_rad) * np.cos(dip_dir_rad),
            np.cos(dip_rad)
        ])
        return normal / np.linalg.norm(normal)

    @staticmethod
    def _project_vector_to_plane(vector, normal):
        """将向量投影到法向量对应的平面"""
        return vector - np.dot(vector, normal) * normal

    @staticmethod
    def _normalize_angle(angle):
        """
        归一化角度到 [-π/2, π/2]

        参数:
            angle: 角度(弧度)

        返回:
            normalized: 归一化后的角度
        """
        # 归一化到 [-π, π]
        angle = angle % (2 * np.pi)
        if angle > np.pi:
            angle -= 2 * np.pi

        # 归一化到 [-π/2, π/2]
        if angle > np.pi/2:
            angle -= np.pi
        elif angle < -np.pi/2:
            angle += np.pi

        return angle


class RotationAngleStatistics:
    """旋转角统计分析"""

    @staticmethod
    def compute_statistics(rotation_angles):
        """
        计算旋转角统计量

        参数:
            rotation_angles: 旋转角数组(弧度)

        返回:
            stats: 统计字典
        """
        if len(rotation_angles) == 0:
            return None

        # 圆形统计
        angles = np.array(rotation_angles)

        # 平均方向(使用圆形平均)
        mean_angle = np.arctan2(
            np.mean(np.sin(angles)),
            np.mean(np.cos(angles))
        )

        # 集中度参数
        R = np.sqrt(
            np.mean(np.sin(angles))**2 + np.mean(np.cos(angles))**2
        )

        # 圆形标准差
        if R > 0:
            circular_std = np.sqrt(-2 * np.log(R))
        else:
            circular_std = np.inf

        return {
            'mean_angle': mean_angle,
            'mean_angle_deg': np.degrees(mean_angle),
            'concentration': R,
            'circular_std': circular_std,
            'circular_std_deg': np.degrees(circular_std),
            'min_angle': np.min(angles),
            'max_angle': np.max(angles),
            'count': len(angles)
        }

    @staticmethod
    def fit_von_mises(rotation_angles):
        """
        拟合Von Mises分布

        参数:
            rotation_angles: 旋转角数组(弧度)

        返回:
            params: Von Mises参数 {'mu': 位置, 'kappa': 集中度}
        """
        from scipy.stats import vonmises

        angles = np.array(rotation_angles)

        # 估计参数
        mu = np.arctan2(np.mean(np.sin(angles)), np.mean(np.cos(angles)))

        # 集中度参数
        R = np.sqrt(np.mean(np.sin(angles))**2 + np.mean(np.cos(angles))**2)

        # 近似估计kappa
        if R < 0.53:
            kappa = 2*R + R**3 + 5*R**5/6
        elif R < 0.85:
            kappa = -0.4 + 1.39*R + 0.43/(1-R)
        else:
            kappa = 1/(R**3 - 4*R**2 + 3*R)

        return {
            'mu': mu,
            'mu_deg': np.degrees(mu),
            'kappa': kappa,
            'R': R
        }
