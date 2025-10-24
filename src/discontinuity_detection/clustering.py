"""
聚类分析模块
用于识别单个不连续面
"""

import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
import logging

logger = logging.getLogger(__name__)


class DBSCANClusterer:
    """基于DBSCAN的聚类器"""

    def __init__(self):
        self.labels = None

    def cluster(self, points, normals, eps=0.1, min_samples=50,
                weight_normal=0.3):
        """
        对点云进行聚类

        参数:
            points: 点坐标数组 (N, 3)
            normals: 法向量数组 (N, 3)
            eps: DBSCAN邻域半径
            min_samples: 最小样本数
            weight_normal: 法向量权重

        返回:
            labels: 聚类标签
        """
        logger.info(f"DBSCAN聚类，eps={eps}, min_samples={min_samples}")

        # 组合空间坐标和法向量信息
        n_points = points.shape[0]

        # 标准化
        scaler_points = StandardScaler()
        scaler_normals = StandardScaler()

        points_scaled = scaler_points.fit_transform(points)
        normals_scaled = scaler_normals.fit_transform(normals)

        # 加权组合
        features = np.hstack([
            points_scaled,
            normals_scaled * weight_normal
        ])

        # DBSCAN聚类
        clusterer = DBSCAN(eps=eps, min_samples=min_samples)
        self.labels = clusterer.fit_predict(features)

        # 统计聚类结果
        n_clusters = len(set(self.labels)) - (1 if -1 in self.labels else 0)
        n_noise = list(self.labels).count(-1)

        logger.info(f"聚类完成：{n_clusters} 个簇，{n_noise} 个噪声点")

        return self.labels

    def refine_clusters(self, points, labels, min_points=30):
        """
        细化聚类结果，移除过小的簇

        参数:
            points: 点坐标数组
            labels: 聚类标签
            min_points: 最小点数阈值

        返回:
            refined_labels: 细化后的标签
        """
        refined_labels = labels.copy()

        for cluster_id in np.unique(labels):
            if cluster_id == -1:
                continue

            cluster_size = np.sum(labels == cluster_id)

            if cluster_size < min_points:
                # 将小簇标记为噪声
                refined_labels[labels == cluster_id] = -1
                logger.info(f"移除小簇 {cluster_id}（{cluster_size} 个点）")

        return refined_labels