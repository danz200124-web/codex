"""
3D点云查看器
基于Open3D的点云可视化
"""

import open3d as o3d
import numpy as np
import logging

logger = logging.getLogger(__name__)


class PointCloudViewer:
    """3D点云查看器"""

    def __init__(self):
        pass

    def show(self, point_cloud, discontinuity_sets=None, window_name="点云查看器"):
        """
        显示3D点云

        参数:
            point_cloud: Open3D点云对象
            discontinuity_sets: 不连续面组字典（可选）
            window_name: 窗口名称
        """
        logger.info("显示3D点云...")

        # 创建可视化器
        vis = o3d.visualization.Visualizer()
        vis.create_window(window_name=window_name, width=1200, height=800)

        # 添加点云
        vis.add_geometry(point_cloud)

        # 如果有不连续面组，用不同颜色显示
        if discontinuity_sets:
            self._color_by_sets(point_cloud, discontinuity_sets)

        # 设置视角
        opt = vis.get_render_option()
        opt.show_coordinate_frame = True
        opt.background_color = np.asarray([0.1, 0.1, 0.1])  # 深灰色背景
        opt.point_size = 2.0

        # 运行可视化器
        logger.info("按Q键退出可视化器")
        vis.run()
        vis.destroy_window()

    def _color_by_sets(self, point_cloud, discontinuity_sets):
        """
        根据不连续面组给点云着色

        参数:
            point_cloud: Open3D点云对象
            discontinuity_sets: 不连续面组字典
        """
        points = np.asarray(point_cloud.points)
        colors = np.zeros_like(points)  # 默认黑色

        # 预定义颜色
        set_colors = [
            [1, 0, 0],      # 红色
            [0, 1, 0],      # 绿色
            [0, 0, 1],      # 蓝色
            [1, 1, 0],      # 黄色
            [1, 0, 1],      # 紫色
            [0, 1, 1],      # 青色
            [1, 0.5, 0],    # 橙色
            [0.5, 0, 1],    # 紫蓝色
        ]

        for i, (set_id, set_data) in enumerate(discontinuity_sets.items()):
            if 'indices' in set_data:
                color_idx = i % len(set_colors)
                colors[set_data['indices']] = set_colors[color_idx]

        # 设置颜色
        point_cloud.colors = o3d.utility.Vector3dVector(colors)

    def save_screenshot(self, point_cloud, output_path, discontinuity_sets=None):
        """
        保存点云截图

        参数:
            point_cloud: Open3D点云对象
            output_path: 输出路径
            discontinuity_sets: 不连续面组字典（可选）
        """
        logger.info(f"保存点云截图: {output_path}")

        # 创建可视化器
        vis = o3d.visualization.Visualizer()
        vis.create_window(visible=False)  # 不显示窗口

        # 添加点云
        if discontinuity_sets:
            self._color_by_sets(point_cloud, discontinuity_sets)
        vis.add_geometry(point_cloud)

        # 设置视角
        opt = vis.get_render_option()
        opt.show_coordinate_frame = True
        opt.background_color = np.asarray([1, 1, 1])  # 白色背景
        opt.point_size = 3.0

        # 保存截图
        vis.capture_screen_image(str(output_path))
        vis.destroy_window()

    def create_mesh_visualization(self, point_cloud, discontinuity_planes=None):
        """
        创建包含不连续面的可视化

        参数:
            point_cloud: Open3D点云对象
            discontinuity_planes: 不连续面平面列表
        """
        geometries = [point_cloud]

        if discontinuity_planes:
            for i, plane in enumerate(discontinuity_planes):
                # 创建平面网格
                mesh = self._create_plane_mesh(plane, size=5.0)

                # 设置半透明颜色
                color_idx = i % 8
                colors = [
                    [1, 0, 0, 0.3],      # 红色
                    [0, 1, 0, 0.3],      # 绿色
                    [0, 0, 1, 0.3],      # 蓝色
                    [1, 1, 0, 0.3],      # 黄色
                    [1, 0, 1, 0.3],      # 紫色
                    [0, 1, 1, 0.3],      # 青色
                    [1, 0.5, 0, 0.3],    # 橙色
                    [0.5, 0, 1, 0.3],    # 紫蓝色
                ]
                mesh.paint_uniform_color(colors[color_idx][:3])
                geometries.append(mesh)

        # 显示
        o3d.visualization.draw_geometries(
            geometries,
            window_name="点云与不连续面",
            width=1200,
            height=800
        )

    def _create_plane_mesh(self, plane_params, size=5.0):
        """
        创建平面网格

        参数:
            plane_params: 平面参数 [a, b, c, d] (ax + by + cz + d = 0)
            size: 平面大小

        返回:
            Open3D三角网格对象
        """
        a, b, c, d = plane_params
        normal = np.array([a, b, c])
        normal = normal / np.linalg.norm(normal)

        # 找到平面上的一点
        if abs(c) > 1e-6:
            point_on_plane = np.array([0, 0, -d/c])
        elif abs(b) > 1e-6:
            point_on_plane = np.array([0, -d/b, 0])
        else:
            point_on_plane = np.array([-d/a, 0, 0])

        # 创建两个正交向量
        if abs(normal[2]) < 0.9:
            v1 = np.cross(normal, [0, 0, 1])
        else:
            v1 = np.cross(normal, [1, 0, 0])
        v1 = v1 / np.linalg.norm(v1)
        v2 = np.cross(normal, v1)
        v2 = v2 / np.linalg.norm(v2)

        # 创建平面顶点
        vertices = [
            point_on_plane + size * (-v1 - v2),
            point_on_plane + size * (v1 - v2),
            point_on_plane + size * (v1 + v2),
            point_on_plane + size * (-v1 + v2),
        ]

        # 创建三角形
        triangles = [[0, 1, 2], [0, 2, 3]]

        # 创建网格
        mesh = o3d.geometry.TriangleMesh()
        mesh.vertices = o3d.utility.Vector3dVector(vertices)
        mesh.triangles = o3d.utility.Vector3iVector(triangles)
        mesh.compute_vertex_normals()

        return mesh

    def show_with_normals(self, point_cloud, normals=None, normal_scale=0.1):
        """
        显示带法向量的点云

        参数:
            point_cloud: Open3D点云对象
            normals: 法向量数组（可选）
            normal_scale: 法向量显示比例
        """
        if normals is None and not point_cloud.has_normals():
            logger.warning("点云没有法向量信息")
            self.show(point_cloud)
            return

        # 创建可视化器
        vis = o3d.visualization.Visualizer()
        vis.create_window(window_name="点云与法向量", width=1200, height=800)

        # 添加点云
        vis.add_geometry(point_cloud)

        # 设置渲染选项
        opt = vis.get_render_option()
        opt.show_coordinate_frame = True
        opt.background_color = np.asarray([0.1, 0.1, 0.1])
        opt.point_size = 2.0

        # 如果有自定义法向量，创建线段几何体
        if normals is not None:
            points = np.asarray(point_cloud.points)
            # 采样显示法向量（避免太密集）
            step = max(1, len(points) // 1000)
            sampled_points = points[::step]
            sampled_normals = normals[::step]

            lines = []
            line_points = []
            for i, (point, normal) in enumerate(zip(sampled_points, sampled_normals)):
                line_points.append(point)
                line_points.append(point + normal * normal_scale)
                lines.append([2*i, 2*i+1])

            line_set = o3d.geometry.LineSet()
            line_set.points = o3d.utility.Vector3dVector(line_points)
            line_set.lines = o3d.utility.Vector2iVector(lines)
            line_set.paint_uniform_color([1, 0, 0])  # 红色法向量

            vis.add_geometry(line_set)

        # 运行可视化器
        logger.info("按Q键退出可视化器")
        vis.run()
        vis.destroy_window()