"""
法向量估计模块
实现鲁棒的点云法向量估计算法
"""

import numpy as np
import open3d as o3d
from sklearn.neighbors import KDTree
from scipy.linalg import svd
import logging

logger = logging.getLogger(__name__)


class NormalEstimator:
    """
    点云法向量估计器
    使用迭代重加权平面拟合算法，能够处理包含噪声和尖锐特征的点云
    """

    def __init__(self):
        self.normals = None
        self.kdtree = None

    def estimate(self, point_cloud, search_radius=0.3, max_nn=30):
        """
        估计点云法向量

        参数:
            point_cloud: Open3D点云对象
            search_radius: 搜索半径（米）
            max_nn: 最大邻近点数

        返回:
            normals: 法向量数组 (N, 3)
        """
        points = np.asarray(point_cloud.points)
        n_points = points.shape[0]

        # 构建KD树
        self.kdtree = KDTree(points, leaf_size=30)

        # 初始化法向量数组
        self.normals = np.zeros((n_points, 3))

        logger.info(f"开始估计 {n_points} 个点的法向量...")

        for i in range(n_points):
            if i % 10000 == 0:
                logger.info(f"进度: {i}/{n_points}")

            # 查找邻近点
            indices = self.kdtree.query_radius(
                points[i:i + 1],
                r=search_radius,
                return_distance=False
            )[0]

            # 限制邻近点数量
            if len(indices) > max_nn:
                distances = np.linalg.norm(points[indices] - points[i], axis=1)
                sorted_indices = np.argsort(distances)
                indices = indices[sorted_indices[:max_nn]]

            if len(indices) < 3:
                # 邻近点太少，使用默认法向量
                self.normals[i] = [0, 0, 1]
                continue

            # 迭代重加权平面拟合
            normal = self._iterative_reweighted_fitting(
                points[indices],
                points[i]
            )

            self.normals[i] = normal

        # 法向量一致性调整
        self._orient_normals_consistently()

        return self.normals

    def _iterative_reweighted_fitting(self, points, center, max_iter=5):
        """
        迭代重加权平面拟合

        参数:
            points: 邻近点坐标
            center: 中心点坐标
            max_iter: 最大迭代次数

        返回:
            normal: 拟合平面法向量
        """
        # 中心化
        centered_points = points - center

        # 初始权重（均匀）
        weights = np.ones(len(points))

        for _ in range(max_iter):
            # 加权协方差矩阵
            weighted_cov = np.dot(
                centered_points.T * weights,
                centered_points
            ) / np.sum(weights)

            # SVD分解
            _, _, vt = svd(weighted_cov)
            normal = vt[2]  # 最小特征值对应的特征向量

            # 更新权重（基于残差）
            residuals = np.abs(np.dot(centered_points, normal))
            sigma = np.median(residuals) * 1.4826  # 鲁棒标准差估计

            if sigma > 0:
                weights = np.exp(-(residuals / (2 * sigma)) ** 2)
            else:
                break

        # 确保法向量朝上
        if normal[2] < 0:
            normal = -normal

        return normal / np.linalg.norm(normal)

    def _orient_normals_consistently(self):
        """法向量一致性调整"""
        # 使用最小生成树方法确保法向量方向一致
        # 这里简化处理，确保大部分法向量朝上
        z_components = self.normals[:, 2]
        flip_mask = z_components < 0
        self.normals[flip_mask] *= -1