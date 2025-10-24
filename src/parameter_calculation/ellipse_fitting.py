"""
椭圆拟合模块
实现基于点云的椭圆参数估计
"""

import numpy as np
from scipy import linalg
import logging

logger = logging.getLogger(__name__)


class EllipseFitter:
    """椭圆拟合器 - 基于代数距离最小化方法"""

    @staticmethod
    def fit(points):
        """
        拟合椭圆到2D点集

        参数:
            points: Nx2或Nx3数组,如果是3D将投影到最佳拟合平面

        返回:
            ellipse_params: 字典包含:
                - center: 椭圆中心 [xc, yc]
                - semi_major: 长半轴长度
                - semi_minor: 短半轴长度
                - angle: 长轴旋转角(弧度)
                - axes_ratio: 短长轴比 (b/a)
        """
        if len(points) < 5:
            logger.warning("椭圆拟合至少需要5个点")
            return None

        plane_frame = None

        # 如果是3D点,投影到2D,同时获取平面基
        if points.shape[1] == 3:
            points_2d, plane_frame = EllipseFitter._project_to_best_plane(
                points, return_frame=True
            )
        else:
            points_2d = points.copy()

        try:
            # 使用直接最小二乘法拟合椭圆
            ellipse_params = EllipseFitter._fit_ellipse_lstsq(points_2d)

            if plane_frame is not None:
                ellipse_params['plane_frame'] = plane_frame

            return ellipse_params

        except Exception as e:
            logger.error(f"椭圆拟合失败: {e}")
            return None

    @staticmethod
    def _project_to_best_plane(points, return_frame=False):
        """将3D点投影到最佳拟合平面

        参数:
            points: Nx3点云
            return_frame: 是否返回平面坐标系

        返回:
            projected: Nx2投影点
            frame (可选): {'origin', 'u', 'v', 'normal'}
        """
        # 计算质心
        centroid = np.mean(points, axis=0)
        centered = points - centroid

        # SVD获取主方向
        _, _, vt = np.linalg.svd(centered.T)

        # 前两个主成分
        u = vt[0]
        v = vt[1]
        normal = np.cross(u, v)
        normal = normal / np.linalg.norm(normal)

        # 投影到2D
        x = np.dot(centered, u)
        y = np.dot(centered, v)

        projected = np.column_stack([x, y])

        if return_frame:
            frame = {
                'origin': centroid,
                'u': u,
                'v': v,
                'normal': normal
            }
            return projected, frame

        return projected

    @staticmethod
    def _fit_ellipse_lstsq(points):
        """
        使用最小二乘法拟合椭圆

        椭圆一般方程: ax^2 + bxy + cy^2 + dx + e*y + f = 0
        约束条件: b^2 - 4ac < 0 (确保是椭圆)
        """
        x = points[:, 0]
        y = points[:, 1]

        # 构造设计矩阵
        D = np.column_stack([x**2, x*y, y**2, x, y, np.ones_like(x)])

        # 约束矩阵 (强制b^2 - 4ac < 0)
        C = np.array([
            [0, 0, 2, 0, 0, 0],
            [0, -1, 0, 0, 0, 0],
            [2, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0]
        ])

        # 求解广义特征值问题
        S = np.dot(D.T, D)
        try:
            eigvals, eigvecs = linalg.eig(S, C)

            # 选择满足约束的特征向量
            valid = np.isreal(eigvals) & (eigvals > 0)
            if not np.any(valid):
                raise ValueError("未找到有效的椭圆解")

            # 选择最小特征值对应的特征向量
            idx = np.argmin(eigvals[valid].real)
            coeffs = eigvecs[:, valid][:, idx].real

        except:
            # 退化到简单最小二乘
            coeffs, _, _, _ = linalg.lstsq(D, np.ones(len(D)))

        # 归一化系数
        a, b, c, d, e, f = coeffs

        # 计算椭圆参数
        return EllipseFitter._coefficients_to_parameters(a, b, c, d, e, f)

    @staticmethod
    def _coefficients_to_parameters(a, b, c, d, e, f):
        """
        将椭圆方程系数转换为几何参数

        参数:
            a, b, c, d, e, f: 椭圆方程系数

        返回:
            字典包含中心、半轴、旋转角等参数
        """
        # 计算中心
        denom = b**2 - 4*a*c
        if abs(denom) < 1e-10:
            # 退化情况
            xc, yc = 0, 0
        else:
            xc = (2*c*d - b*e) / denom
            yc = (2*a*e - b*d) / denom

        # 计算旋转角
        if abs(b) < 1e-10:
            if a < c:
                angle = 0
            else:
                angle = np.pi/2
        else:
            angle = 0.5 * np.arctan2(b, a - c)

        # 计算半轴长度
        cos_a = np.cos(angle)
        sin_a = np.sin(angle)

        # 转换到旋转坐标系
        A = a * cos_a**2 + b * cos_a * sin_a + c * sin_a**2
        C = a * sin_a**2 - b * cos_a * sin_a + c * cos_a**2
        F = a * xc**2 + b * xc * yc + c * yc**2 - f

        if abs(A) > 1e-10 and abs(C) > 1e-10 and F != 0:
            semi_major = np.sqrt(abs(F / A))
            semi_minor = np.sqrt(abs(F / C))
        else:
            # 退化情况,使用点云范围估计
            semi_major = 1.0
            semi_minor = 0.5

        # 确保semi_major >= semi_minor
        if semi_minor > semi_major:
            semi_major, semi_minor = semi_minor, semi_major
            angle += np.pi/2

        # 归一化角度到[-pi/2, pi/2]
        angle = angle % np.pi
        if angle > np.pi/2:
            angle -= np.pi

        return {
            'center': np.array([xc, yc]),
            'semi_major': semi_major,
            'semi_minor': semi_minor,
            'angle': angle,
            'axes_ratio': semi_minor / semi_major if semi_major > 0 else 0,
            'major_axis_length': 2 * semi_major,
            'minor_axis_length': 2 * semi_minor
        }

    @staticmethod
    def fit_minimum_bounding_ellipse(points):
        """
        拟合最小外接椭圆(替代方法)

        参数:
            points: Nx2点集

        返回:
            ellipse_params: 椭圆参数字典
        """
        if len(points) < 5:
            return None

        frame = None
        # 投影到2D(如果需要)
        if points.shape[1] == 3:
            points_2d, frame = EllipseFitter._project_to_best_plane(
                points, return_frame=True
            )
        else:
            points_2d = points.copy()

        # 使用PCA估计主轴方向
        centroid = np.mean(points_2d, axis=0)
        centered = points_2d - centroid

        # 协方差矩阵
        cov = np.cov(centered.T)
        eigvals, eigvecs = np.linalg.eig(cov)

        # 排序特征值
        idx = eigvals.argsort()[::-1]
        eigvals = eigvals[idx]
        eigvecs = eigvecs[:, idx]

        # 长轴方向
        angle = np.arctan2(eigvecs[1, 0], eigvecs[0, 0])

        # 旋转到主轴坐标系
        cos_a = np.cos(-angle)
        sin_a = np.sin(-angle)
        rot_matrix = np.array([[cos_a, -sin_a], [sin_a, cos_a]])
        rotated = np.dot(centered, rot_matrix.T)

        # 计算半轴长度(使用最大范围)
        semi_major = np.max(np.abs(rotated[:, 0]))
        semi_minor = np.max(np.abs(rotated[:, 1]))

        ellipse = {
            'center': centroid,
            'semi_major': semi_major,
            'semi_minor': semi_minor,
            'angle': angle,
            'axes_ratio': semi_minor / semi_major if semi_major > 0 else 0,
            'major_axis_length': 2 * semi_major,
            'minor_axis_length': 2 * semi_minor
        }

        if frame is not None:
            ellipse['plane_frame'] = frame

        return ellipse
