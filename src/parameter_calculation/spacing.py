"""
间距计算模块
计算不连续面间距
"""

import numpy as np
import logging

logger = logging.getLogger(__name__)


class SpacingCalculator:
    """间距计算器"""

    @staticmethod
    def calculate(discontinuity_set, method='normal'):
        """
        计算不连续面间距

        参数:
            discontinuity_set: 不连续面数据列表
            method: 计算方法 ('normal', 'scanline')

        返回:
            spacing_params: 间距参数
        """
        if method == 'normal':
            return SpacingCalculator._calculate_normal_spacing(discontinuity_set)
        elif method == 'scanline':
            return SpacingCalculator._calculate_scanline_spacing(discontinuity_set)
        else:
            raise ValueError(f"未知的计算方法: {method}")

    @staticmethod
    def _calculate_normal_spacing(disc_sets):
        """
        计算法向间距

        参数:
            disc_sets: 同组不连续面列表

        返回:
            spacing_params: 间距参数
        """
        if not isinstance(disc_sets, list):
            disc_sets = [disc_sets]

        if len(disc_sets) < 2:
            logger.warning("不连续面数量不足，无法计算间距")
            return None

        # 提取平面参数
        plane_params_list = []
        for disc in disc_sets:
            if 'plane_params' in disc:
                plane_params_list.append(disc['plane_params'])

        if len(plane_params_list) < 2:
            return None

        # 计算所有平面对之间的间距
        spacings = []

        for i in range(len(plane_params_list)):
            for j in range(i + 1, len(plane_params_list)):
                # 两个平行平面之间的距离
                # ax + by + cz + d1 = 0
                # ax + by + cz + d2 = 0
                p1 = plane_params_list[i]
                p2 = plane_params_list[j]

                # 检查是否近似平行
                normal1 = p1[:3] / np.linalg.norm(p1[:3])
                normal2 = p2[:3] / np.linalg.norm(p2[:3])

                cos_angle = np.abs(np.dot(normal1, normal2))
                if cos_angle > 0.9:  # 夹角小于25度
                    # 计算间距
                    spacing = abs(p1[3] - p2[3]) / np.linalg.norm(p1[:3])
                    spacings.append(spacing)

        if not spacings:
            return None

        return {
            'mean_spacing': np.mean(spacings),
            'std_spacing': np.std(spacings),
            'min_spacing': np.min(spacings),
            'max_spacing': np.max(spacings),
            'n_measurements': len(spacings)
        }

    @staticmethod
    def _calculate_scanline_spacing(disc_sets, scanline=None):
        """
        沿测线计算间距

        参数:
            disc_sets: 不连续面列表
            scanline: 测线参数

        返回:
            spacing_params: 间距参数
        """
        if scanline is None:
            logger.warning("未提供测线参数")
            return None

        # 计算每个不连续面与测线的交点
        intersections = []

        start = np.array(scanline['start'])
        end = np.array(scanline['end'])
        line_vector = end - start
        line_length = np.linalg.norm(line_vector)
        line_direction = line_vector / line_length

        for disc in disc_sets:
            if 'plane_params' not in disc:
                continue

            # 计算交点
            plane = disc['plane_params']
            normal = plane[:3]
            d = plane[3]

            # 线参数方程: P = start + t * direction
            # 平面方程: n·P + d = 0

            denom = np.dot(normal, line_direction)
            if abs(denom) > 1e-6:
                t = -(np.dot(normal, start) + d) / denom

                if 0 <= t <= line_length:
                    intersections.append(t)

        if len(intersections) < 2:
            return None

        # 排序交点
        intersections.sort()

        # 计算间距
        spacings = np.diff(intersections)

        return {
            'mean_spacing': np.mean(spacings),
            'std_spacing': np.std(spacings),
            'min_spacing': np.min(spacings),
            'max_spacing': np.max(spacings),
            'n_measurements': len(spacings)
        }