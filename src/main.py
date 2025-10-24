"""
岩体不连续面自动检测与表征系统
基于UAV-SfM摄影测量和3D点云处理
"""

import numpy as np
import argparse
import logging
from pathlib import Path
import json

from point_cloud_processing.loader import PointCloudLoader
from point_cloud_processing.normal_estimation import NormalEstimator
from point_cloud_processing.preprocessing import PointCloudPreprocessor
from discontinuity_detection.detector import DiscontinuityDetector
from discontinuity_detection.stereonet import StereonetAnalyzer
from discontinuity_detection.kde_analysis import KDEAnalyzer
from parameter_calculation.orientation import OrientationCalculator
from parameter_calculation.trace_analysis import TraceAnalyzer
from parameter_calculation.spacing import SpacingCalculator
from parameter_calculation.frequency import FrequencyCalculator
from visualization.visualizer import Visualizer

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RockDiscontinuityAnalyzer:
    """
    岩体不连续面分析主类
    整合所有分析模块，提供完整的工作流程
    """

    def __init__(self, config_file=None):
        """
        初始化分析器

        参数:
            config_file: 配置文件路径（可选）
        """
        self.config = self._load_config(config_file)
        self.point_cloud = None
        self.normals = None
        self.discontinuity_sets = None
        self.parameters = {}

        # 初始化各模块
        self.loader = PointCloudLoader()
        self.preprocessor = PointCloudPreprocessor()
        self.normal_estimator = NormalEstimator()
        self.detector = DiscontinuityDetector()
        self.stereonet_analyzer = StereonetAnalyzer()
        self.kde_analyzer = KDEAnalyzer()
        self.visualizer = Visualizer()

    def _load_config(self, config_file):
        """加载配置文件"""
        if config_file and Path(config_file).exists():
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # 默认配置
            return {
                "preprocessing": {
                    "voxel_size": 0.05,  # 体素大小（米）
                    "remove_outliers": True,
                    "outlier_nb_neighbors": 20,
                    "outlier_std_ratio": 2.0
                },
                "normal_estimation": {
                    "search_radius": 0.3,  # 搜索半径（米）
                    "max_nn": 30  # 最大邻近点数
                },
                "clustering": {
                    "eps": 0.1,  # DBSCAN参数
                    "min_samples": 50,
                    "angle_threshold": 30  # 角度阈值（度）
                },
                "kde": {
                    "bin_size": 256,  # KDE网格大小
                    "min_angle_between_sets": 20  # 主要组之间最小角度（度）
                }
            }

    def load_point_cloud(self, file_path):
        """
        加载点云数据

        参数:
            file_path: 点云文件路径（支持.txt, .xyz, .ply, .pcd等格式）
        """
        logger.info(f"正在加载点云: {file_path}")
        self.point_cloud = self.loader.load(file_path)
        logger.info(f"成功加载 {len(self.point_cloud.points)} 个点")

    def preprocess(self):
        """预处理点云"""
        logger.info("开始预处理点云...")

        # 下采样
        if self.config["preprocessing"]["voxel_size"] > 0:
            self.point_cloud = self.preprocessor.voxel_downsample(
                self.point_cloud,
                self.config["preprocessing"]["voxel_size"]
            )

        # 移除离群点
        if self.config["preprocessing"]["remove_outliers"]:
            self.point_cloud = self.preprocessor.remove_outliers(
                self.point_cloud,
                nb_neighbors=self.config["preprocessing"]["outlier_nb_neighbors"],
                std_ratio=self.config["preprocessing"]["outlier_std_ratio"]
            )

        logger.info(f"预处理完成，剩余 {len(self.point_cloud.points)} 个点")

    def estimate_normals(self):
        """估计点云法向量"""
        logger.info("开始估计法向量...")
        self.normals = self.normal_estimator.estimate(
            self.point_cloud,
            search_radius=self.config["normal_estimation"]["search_radius"],
            max_nn=self.config["normal_estimation"]["max_nn"]
        )
        logger.info("法向量估计完成")

    def detect_discontinuity_sets(self):
        """检测不连续面组"""
        logger.info("开始检测不连续面组...")

        # 立体投影分析
        poles = self.stereonet_analyzer.compute_poles(self.normals)

        # 核密度估计
        density, main_poles = self.kde_analyzer.analyze(
            poles,
            bin_size=self.config["kde"]["bin_size"],
            min_angle=self.config["kde"]["min_angle_between_sets"]
        )

        # 聚类分析
        self.discontinuity_sets = self.detector.detect(
            self.point_cloud,
            self.normals,
            main_poles,
            eps=self.config["clustering"]["eps"],
            min_samples=self.config["clustering"]["min_samples"],
            angle_threshold=self.config["clustering"]["angle_threshold"]
        )

        logger.info(f"检测到 {len(self.discontinuity_sets)} 个不连续面组")

    def calculate_parameters(self):
        """计算不连续面参数"""
        logger.info("开始计算不连续面参数...")

        for i, disc_set in enumerate(self.discontinuity_sets):
            logger.info(f"计算第 {i + 1} 组参数...")

            # 产状
            orientation = OrientationCalculator.calculate(disc_set)

            # 迹长
            trace_length = TraceAnalyzer.analyze(disc_set)

            # 间距
            spacing = SpacingCalculator.calculate(disc_set)

            # 频率
            frequency = FrequencyCalculator.calculate(disc_set)

            self.parameters[f"set_{i + 1}"] = {
                "orientation": orientation,
                "trace_length": trace_length,
                "spacing": spacing,
                "frequency": frequency
            }

        logger.info("参数计算完成")

    def visualize_results(self):
        """可视化结果"""
        logger.info("生成可视化结果...")

        # 3D点云可视化
        self.visualizer.show_point_cloud(self.point_cloud, self.discontinuity_sets)

        # 立体投影图
        self.visualizer.plot_stereonet(self.normals, self.discontinuity_sets)

        # 密度云图
        self.visualizer.plot_density_contour(self.normals)

        # 参数统计图表
        self.visualizer.plot_statistics(self.parameters)

        logger.info("可视化完成")

    def save_results(self, output_dir):
        """
        保存分析结果

        参数:
            output_dir: 输出目录
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 保存参数
        with open(output_path / "parameters.json", 'w') as f:
            json.dump(self.parameters, f, indent=2)

        # 保存不连续面点云
        for i, disc_set in enumerate(self.discontinuity_sets):
            disc_set.save(output_path / f"discontinuity_set_{i + 1}.ply")

        logger.info(f"结果已保存至: {output_path}")

    def run_analysis(self, input_file, output_dir):
        """
        运行完整分析流程

        参数:
            input_file: 输入点云文件
            output_dir: 输出目录
        """
        # 1. 加载数据
        self.load_point_cloud(input_file)

        # 2. 预处理
        self.preprocess()

        # 3. 估计法向量
        self.estimate_normals()

        # 4. 检测不连续面组
        self.detect_discontinuity_sets()

        # 5. 计算参数
        self.calculate_parameters()

        # 6. 可视化结果
        self.visualize_results()

        # 7. 保存结果
        self.save_results(output_dir)

        logger.info("分析完成！")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='岩体不连续面自动检测与表征系统')
    parser.add_argument('input', help='输入点云文件路径')
    parser.add_argument('-o', '--output', default='./output', help='输出目录')
    parser.add_argument('-c', '--config', help='配置文件路径')

    args = parser.parse_args()

    # 创建分析器并运行
    analyzer = RockDiscontinuityAnalyzer(config_file=args.config)
    analyzer.run_analysis(args.input, args.output)


if __name__ == '__main__':
    main()