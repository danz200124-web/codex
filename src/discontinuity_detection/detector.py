"""
不连续面检测主模块
整合各种检测算法
"""

import numpy as np
import logging
from .clustering import DBSCANClusterer
from .plane_fitting import PlaneFitter

logger = logging.getLogger(__name__)


class DiscontinuityDetector:
    """不连续面检测器"""

    def __init__(self):
        self.clusterer = DBSCANClusterer()
        self.plane_fitter = PlaneFitter()

    def detect(self, point_cloud, normals, main_poles,
               eps=0.1, min_samples=50, angle_threshold=30):
        """
        检测不连续面

        参数:
            point_cloud: 点云对象
            normals: 法向量数组
            main_poles: 主要极点列表
            eps: DBSCAN聚类参数
            min_samples: 最小样本数
            angle_threshold: 角度阈值（度）

        返回:
            discontinuity_sets: 不连续面组列表
        """
        logger.info("开始检测不连续面...")

        points = np.asarray(point_cloud.points)
        discontinuity_sets = []

        # 对每个主要极点进行处理
        for i, pole in enumerate(main_poles):
            logger.info(f"处理第 {i + 1} 组...")

            # 获取属于该组的点
            group_mask = self._assign_points_to_pole(
                normals, pole, angle_threshold
            )

            if np.sum(group_mask) < min_samples:
                logger.warning(f"第 {i + 1} 组点数太少，跳过")
                continue

            group_points = points[group_mask]
            group_normals = normals[group_mask]

            # 聚类分析识别单个不连续面
            clusters = self.clusterer.cluster(
                group_points,
                group_normals,
                eps=eps,
                min_samples=min_samples
            )

            # 对每个聚类进行平面拟合
            for cluster_id in np.unique(clusters):
                if cluster_id == -1:  # 噪声点
                    continue

                cluster_mask = clusters == cluster_id
                cluster_points = group_points[cluster_mask]

                # 拟合平面
                plane_params = self.plane_fitter.fit(cluster_points)

                # 计算不连续面属性
                discontinuity = {
                    'set_id': i + 1,
                    'cluster_id': cluster_id,
                    'points': cluster_points,
                    'plane_params': plane_params,
                    'normal': plane_params[:3],
                    'orientation': self._normal_to_orientation(plane_params[:3]),
                    'num_points': len(cluster_points)
                }

                discontinuity_sets.append(discontinuity)

        logger.info(f"检测完成，共找到 {len(discontinuity_sets)} 个不连续面")
        return discontinuity_sets

    def _assign_points_to_pole(self, normals, pole, angle_threshold):
        """
        将点分配到最近的极点

        参数:
            normals: 法向量数组
            pole: 极点信息
            angle_threshold: 角度阈值（度）

        返回:
            mask: 布尔掩码
        """
        # 从极点信息中提取法向量
        pole_normal = self._orientation_to_normal(
            pole['dip_direction'],
            pole['dip']
        )

        # 计算夹角
        angles = np.arccos(np.clip(np.abs(np.dot(normals, pole_normal)), -1, 1))
        angles_deg = np.degrees(angles)

        # 返回角度小于阈值的点
        return angles_deg < angle_threshold

    def _orientation_to_normal(self, dip_direction, dip):
        """产状转换为法向量"""
        dd_rad = np.radians(dip_direction)
        dip_rad = np.radians(dip)

        nx = np.sin(dip_rad) * np.sin(dd_rad)
        ny = np.sin(dip_rad) * np.cos(dd_rad)
        nz = np.cos(dip_rad)

        return np.array([nx, ny, nz])

    def _normal_to_orientation(self, normal):
        """法向量转换为产状"""
        nx, ny, nz = normal / np.linalg.norm(normal)

        # 计算倾向
        dip_direction = np.degrees(np.arctan2(nx, ny))
        if dip_direction < 0:
            dip_direction += 360

        # 计算倾角
        dip = np.degrees(np.arccos(np.abs(nz)))

        return {
            'dip_direction': dip_direction,
            'dip': dip
        }