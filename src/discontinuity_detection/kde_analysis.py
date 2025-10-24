"""
核密度估计分析模块
用于识别主要不连续面组
"""

import numpy as np
from scipy.stats import gaussian_kde
from scipy.signal import find_peaks
import matplotlib.pyplot as plt
import logging

logger = logging.getLogger(__name__)


class KDEAnalyzer:
    """
    基于核密度估计的极点分析器
    在立体投影上进行密度分析，识别主要不连续面组
    """

    def __init__(self):
        self.density = None
        self.main_poles = None

    def analyze(self, poles, bin_size=256, min_angle=20, max_sets=10):
        """
        分析极点分布，识别主要不连续面组

        参数:
            poles: 极点坐标数组 (N, 2) - 立体投影坐标
            bin_size: 密度网格大小
            min_angle: 主要组之间最小角度（度）
            max_sets: 最大不连续面组数

        返回:
            density: 密度矩阵
            main_poles: 主要极点列表
        """
        logger.info("开始核密度估计分析...")

        # 创建网格
        x_grid = np.linspace(-1, 1, bin_size)
        y_grid = np.linspace(-1, 1, bin_size)
        xx, yy = np.meshgrid(x_grid, y_grid)
        grid_points = np.vstack([xx.ravel(), yy.ravel()])

        # 过滤有效极点（在单位圆内）
        valid_mask = np.sqrt(poles[:, 0] ** 2 + poles[:, 1] ** 2) <= 1
        valid_poles = poles[valid_mask]

        if len(valid_poles) < 10:
            logger.warning("有效极点数量太少，无法进行密度分析")
            return None, []

        # 核密度估计
        kde = gaussian_kde(valid_poles.T, bw_method='scott')
        self.density = kde(grid_points).reshape(xx.shape)

        # 寻找密度峰值
        self.main_poles = self._find_density_peaks(
            xx, yy, self.density,
            min_angle=min_angle,
            max_sets=max_sets
        )

        logger.info(f"识别到 {len(self.main_poles)} 个主要不连续面组")

        return self.density, self.main_poles

    def _find_density_peaks(self, xx, yy, density, min_angle=20, max_sets=10):
        """
        寻找密度峰值点

        参数:
            xx, yy: 网格坐标
            density: 密度矩阵
            min_angle: 峰值之间最小角度（度）
            max_sets: 最大峰值数

        返回:
            peaks: 峰值点列表
        """
        # 寻找局部最大值
        flat_density = density.flatten()
        sorted_indices = np.argsort(flat_density)[::-1]

        peaks = []
        min_angle_rad = np.radians(min_angle)

        for idx in sorted_indices:
            if len(peaks) >= max_sets:
                break

            # 获取峰值坐标
            i, j = np.unravel_index(idx, density.shape)
            x, y = xx[i, j], yy[i, j]

            # 检查是否在单位圆内
            if x ** 2 + y ** 2 > 1:
                continue

            # 检查与已有峰值的角度
            too_close = False
            for px, py, _ in peaks:
                angle = self._calculate_angle_between_poles(
                    (x, y), (px, py)
                )
                if angle < min_angle_rad:
                    too_close = True
                    break

            if not too_close:
                peaks.append((x, y, flat_density[idx]))

        # 转换为产状
        main_poles = []
        for x, y, density_value in peaks:
            dip_dir, dip = self._stereo_to_orientation(x, y)
            main_poles.append({
                'stereo_x': x,
                'stereo_y': y,
                'dip_direction': dip_dir,
                'dip': dip,
                'density': density_value
            })

        return main_poles

    def _calculate_angle_between_poles(self, pole1, pole2):
        """计算两个极点之间的角度"""
        # 将立体投影坐标转换为单位向量
        v1 = self._stereo_to_vector(pole1[0], pole1[1])
        v2 = self._stereo_to_vector(pole2[0], pole2[1])

        # 计算夹角
        cos_angle = np.clip(np.dot(v1, v2), -1, 1)
        return np.arccos(cos_angle)

    def _stereo_to_vector(self, x, y):
        """立体投影坐标转换为单位向量"""
        r2 = x ** 2 + y ** 2
        if r2 > 1:
            return np.array([0, 0, 1])

        z = (1 - r2) / (1 + r2)
        scale = 2 / (1 + r2)
        return np.array([x * scale, y * scale, z])

    def _stereo_to_orientation(self, x, y):
        """立体投影坐标转换为产状"""
        vector = self._stereo_to_vector(x, y)

        # 计算倾向
        dip_direction = np.degrees(np.arctan2(vector[1], vector[0]))
        if dip_direction < 0:
            dip_direction += 360

        # 计算倾角
        dip = np.degrees(np.arccos(np.abs(vector[2])))

        return dip_direction, dip

    def plot_density_map(self, save_path=None):
        """
        绘制密度云图

        参数:
            save_path: 保存路径（可选）
        """
        if self.density is None:
            logger.warning("尚未进行密度分析")
            return

        fig, ax = plt.subplots(figsize=(10, 10))

        # 绘制密度等值线
        x = np.linspace(-1, 1, self.density.shape[0])
        y = np.linspace(-1, 1, self.density.shape[1])

        # 只在单位圆内绘制
        mask = np.sqrt(x[:, np.newaxis] ** 2 + y[np.newaxis, :] ** 2) <= 1
        masked_density = np.ma.masked_where(~mask.T, self.density)

        contour = ax.contour(x, y, masked_density, levels=20, colors='black', alpha=0.3)
        contourf = ax.contourf(x, y, masked_density, levels=20, cmap='hot')

        # 绘制单位圆
        circle = plt.Circle((0, 0), 1, fill=False, color='black', linewidth=2)
        ax.add_patch(circle)

        # 标记主要极点
        if self.main_poles:
            for i, pole in enumerate(self.main_poles):
                ax.plot(pole['stereo_x'], pole['stereo_y'], 'b*', markersize=15)
                ax.text(pole['stereo_x'] + 0.05, pole['stereo_y'] + 0.05,
                        f"S{i + 1}", fontsize=12, fontweight='bold')

        ax.set_xlim([-1.1, 1.1])
        ax.set_ylim([-1.1, 1.1])
        ax.set_aspect('equal')
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_title('极点密度分布图（下半球投影）')

        plt.colorbar(contourf, ax=ax, label='密度')

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"密度图已保存至: {save_path}")
        else:
            plt.show()