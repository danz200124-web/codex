"""
UED模型统计分布模块
实现Fisher分布、Von Mises分布和其他统计分布
"""

import numpy as np
from scipy.stats import vonmises, gamma, norm, beta as beta_dist
import logging

logger = logging.getLogger(__name__)


class FisherDistribution:
    """Fisher分布 - 用于裂隙产状"""

    @staticmethod
    def fit(orientations):
        """
        拟合Fisher分布

        参数:
            orientations: 产状列表 [{'dip_direction': dd, 'dip': d}, ...]

        返回:
            params: Fisher分布参数 {'mean_orientation', 'kappa'}
        """
        if len(orientations) == 0:
            return None

        # 转换为单位向量
        normals = []
        for ori in orientations:
            normal = FisherDistribution._orientation_to_normal(
                ori['dip_direction'],
                ori['dip']
            )
            normals.append(normal)

        normals = np.array(normals)

        # 计算结果向量
        sum_vector = np.sum(normals, axis=0)
        resultant_length = np.linalg.norm(sum_vector)
        N = len(normals)

        if resultant_length == 0:
            logger.warning("方向数据过于分散,无法拟合Fisher分布")
            return None

        mean_normal = sum_vector / resultant_length
        R_bar = resultant_length / N

        if R_bar < 1e-6:
            logger.warning("方向数据集中度过低,无法估计kappa")
            return None

        # 按Best & Fisher (1981)近似估计kappa
        if R_bar < 0.53:
            kappa = 2 * R_bar + R_bar**3 + 5 * R_bar**5 / 6
        elif R_bar < 0.85:
            kappa = -0.4 + 1.39 * R_bar + 0.43 / (1 - R_bar)
        else:
            denom = R_bar**3 - 4 * R_bar**2 + 3 * R_bar
            denom = max(denom, 1e-6)
            kappa = 1 / denom

        # 小样本修正
        if N < 15:
            if kappa < 2:
                kappa = max(kappa - 2 / (N * max(kappa, 1e-6)), 1e-6)
            else:
                kappa = kappa * (N - 1)**3 / (N**3 + N)

        # 转换回产状
        mean_orientation = FisherDistribution._normal_to_orientation(mean_normal)

        return {
            'mean_orientation': mean_orientation,
            'kappa': kappa,
            'R_bar': R_bar,
            'N': N
        }

    @staticmethod
    def sample(params, n_samples=1):
        """
        从Fisher分布采样

        参数:
            params: Fisher参数字典
            n_samples: 采样数量

        返回:
            orientations: 产状列表
        """
        mean_ori = params['mean_orientation']
        kappa = params['kappa']

        # 转换为均值向量
        mean_normal = FisherDistribution._orientation_to_normal(
            mean_ori['dip_direction'],
            mean_ori['dip']
        )

        # 采样
        samples = []
        for _ in range(n_samples):
            # 使用拒绝采样
            normal = FisherDistribution._sample_fisher(mean_normal, kappa)
            orientation = FisherDistribution._normal_to_orientation(normal)
            samples.append(orientation)

        return samples

    @staticmethod
    def _sample_fisher(mean_direction, kappa):
        """Fisher分布采样(基于von Mises-Fisher分布解析采样)"""
        if kappa < 1e-6:
            # 等方位分布
            vec = np.random.normal(size=3)
            return vec / np.linalg.norm(vec)

        u = np.random.uniform()
        if kappa > 50:
            cos_theta = 1 + np.log(u + (1 - u) * np.exp(-2 * kappa)) / kappa
        else:
            cos_theta = (1 / kappa) * np.log(
                u * np.exp(kappa) + (1 - u) * np.exp(-kappa)
            )
        cos_theta = np.clip(cos_theta, -1.0, 1.0)
        sin_theta = np.sqrt(max(0.0, 1 - cos_theta**2))

        phi = np.random.uniform(0, 2 * np.pi)
        x = sin_theta * np.cos(phi)
        y = sin_theta * np.sin(phi)
        z = cos_theta

        local_sample = np.array([x, y, z])

        # 旋转到mean_direction
        rotated = FisherDistribution._rotate_to_direction(local_sample, mean_direction)

        return rotated / np.linalg.norm(rotated)

    @staticmethod
    def _rotate_to_direction(vector, target_direction):
        """将向量从z轴旋转到目标方向"""
        z_axis = np.array([0, 0, 1])
        target = target_direction / np.linalg.norm(target_direction)

        # 旋转轴
        axis = np.cross(z_axis, target)
        axis_norm = np.linalg.norm(axis)

        if axis_norm < 1e-10:
            # 平行或反平行
            if np.dot(z_axis, target) > 0:
                return vector
            else:
                return -vector

        axis = axis / axis_norm

        # 旋转角
        angle = np.arccos(np.clip(np.dot(z_axis, target), -1, 1))

        # Rodrigues旋转公式
        rotated = (vector * np.cos(angle) +
                   np.cross(axis, vector) * np.sin(angle) +
                   axis * np.dot(axis, vector) * (1 - np.cos(angle)))

        return rotated

    @staticmethod
    def _orientation_to_normal(dip_direction, dip):
        """产状转法向量"""
        dd_rad = np.radians(dip_direction)
        dip_rad = np.radians(dip)

        nx = np.sin(dip_rad) * np.sin(dd_rad)
        ny = np.sin(dip_rad) * np.cos(dd_rad)
        nz = np.cos(dip_rad)

        return np.array([nx, ny, nz])

    @staticmethod
    def _normal_to_orientation(normal):
        """法向量转产状"""
        nx, ny, nz = normal / np.linalg.norm(normal)

        # 确保向下
        if nz < 0:
            nx, ny, nz = -nx, -ny, -nz

        # 倾向
        dip_direction = np.degrees(np.arctan2(nx, ny))
        if dip_direction < 0:
            dip_direction += 360

        # 倾角
        dip = np.degrees(np.arccos(np.clip(nz, 0, 1)))

        return {'dip_direction': dip_direction, 'dip': dip}


class VonMisesDistribution:
    """Von Mises分布 - 用于旋转角"""

    @staticmethod
    def fit(angles):
        """
        拟合Von Mises分布

        参数:
            angles: 角度数组(弧度)

        返回:
            params: {'mu': 均值方向, 'kappa': 集中度}
        """
        angles = np.array(angles)

        # 圆形平均
        mu = np.arctan2(np.mean(np.sin(angles)), np.mean(np.cos(angles)))

        # 集中度
        R = np.sqrt(np.mean(np.sin(angles))**2 + np.mean(np.cos(angles))**2)

        # 估计kappa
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

    @staticmethod
    def sample(params, n_samples=1):
        """
        从Von Mises分布采样

        参数:
            params: Von Mises参数
            n_samples: 采样数量

        返回:
            angles: 角度数组(弧度)
        """
        mu = params['mu']
        kappa = params['kappa']

        # 使用scipy
        samples = vonmises.rvs(kappa, loc=mu, size=n_samples)

        # 归一化到[-π/2, π/2]
        samples = np.where(samples > np.pi/2, samples - np.pi, samples)
        samples = np.where(samples < -np.pi/2, samples + np.pi, samples)

        return samples


class SizeDistributions:
    """尺寸参数分布"""

    @staticmethod
    def fit_gamma(data):
        """
        拟合Gamma分布(用于长轴长度)

        参数:
            data: 长轴长度数组

        返回:
            params: {'shape': α, 'scale': β}
        """
        data = np.array(data)
        data = data[data > 0]  # 移除非正值

        if len(data) == 0:
            return None

        # 使用scipy拟合
        from scipy.stats import gamma as gamma_dist
        shape, loc, scale = gamma_dist.fit(data, floc=0)

        return {
            'shape': shape,
            'scale': scale,
            'mean': shape * scale,
            'std': np.sqrt(shape) * scale,
            'distribution': 'gamma'
        }

    @staticmethod
    def sample_gamma(params, n_samples=1):
        """从Gamma分布采样"""
        shape = params['shape']
        scale = params['scale']

        return np.random.gamma(shape, scale, n_samples)

    @staticmethod
    def fit_beta(data):
        """
        拟合Beta分布(用于短长轴比,满足0-1边界)

        参数:
            data: 轴长比数组
        """
        data = np.array(data)
        data = data[(data > 0) & (data < 1)]

        if len(data) == 0:
            return None

        # 为避免MLE不收敛,先对数据做轻微截断
        clipped = np.clip(data, 1e-6, 1 - 1e-6)

        try:
            alpha, beta_param, _, _ = beta_dist.fit(
                clipped, floc=0, fscale=1
            )
        except Exception as exc:
            logger.warning(f"Beta分布拟合失败,原因: {exc}")
            return None

        mean = alpha / (alpha + beta_param)
        var = (alpha * beta_param) / (
            (alpha + beta_param)**2 * (alpha + beta_param + 1)
        )

        return {
            'alpha': alpha,
            'beta': beta_param,
            'mean': mean,
            'std': np.sqrt(var),
            'distribution': 'beta'
        }

    @staticmethod
    def sample_beta(params, n_samples=1):
        """从Beta分布采样"""
        alpha = params['alpha']
        beta_param = params['beta']
        return beta_dist.rvs(alpha, beta_param, size=n_samples)

    @staticmethod
    def fit_normal(data):
        """
        拟合正态分布(用于短长轴比)

        参数:
            data: 短长轴比数组

        返回:
            params: {'mean': μ, 'std': σ}
        """
        data = np.array(data)

        # 截断到[0, 1]
        data = data[(data > 0) & (data <= 1)]

        if len(data) == 0:
            return None

        mean = np.mean(data)
        std = np.std(data)

        return {
            'mean': mean,
            'std': std,
            'distribution': 'truncated_normal'
        }

    @staticmethod
    def sample_normal(params, n_samples=1):
        """从正态分布采样(截断到[0,1])"""
        mean = params['mean']
        std = params['std']

        samples = np.random.normal(mean, std, n_samples)

        # 截断
        samples = np.clip(samples, 0, 1)

        return samples


class UEDModelParameters:
    """UED模型完整参数估计"""

    @staticmethod
    def estimate_from_discontinuities(discontinuity_sets, use_ellipse=True):
        """
        从检测到的不连续面估计UED模型参数

        参数:
            discontinuity_sets: 不连续面列表
            use_ellipse: 是否使用椭圆模型

        返回:
            ued_params: UED模型参数字典
        """
        if len(discontinuity_sets) == 0:
            return None

        # 收集数据
        orientations = []
        rotation_angles = []
        major_axis_lengths = []
        axes_ratios = []

        for disc_set in discontinuity_sets:
            if 'orientation' in disc_set:
                orientations.append(disc_set['orientation'])

            # 如果有椭圆参数
            if use_ellipse and 'trace_params' in disc_set:
                trace = disc_set['trace_params']
                if 'ellipse' in trace:
                    ellipse = trace['ellipse']
                    major_axis_lengths.append(ellipse['major_axis_length'])
                    axes_ratios.append(ellipse['axes_ratio'])

                    # 计算旋转角
                    if 'rotation_angle' in disc_set:
                        rotation_angles.append(disc_set['rotation_angle'])

        # 拟合分布
        ued_params = {}

        # 产状分布
        if len(orientations) > 0:
            fisher_params = FisherDistribution.fit(orientations)
            if fisher_params:
                ued_params['orientation'] = fisher_params

        # 旋转角分布
        if len(rotation_angles) > 0:
            vonmises_params = VonMisesDistribution.fit(rotation_angles)
            if vonmises_params:
                ued_params['rotation_angle'] = vonmises_params

        # 长轴长度分布
        if len(major_axis_lengths) > 0:
            gamma_params = SizeDistributions.fit_gamma(major_axis_lengths)
            if gamma_params:
                ued_params['major_axis_length'] = gamma_params

        # 短长轴比分布
        if len(axes_ratios) > 0:
            beta_params = SizeDistributions.fit_beta(axes_ratios)
            if beta_params:
                ued_params['axes_ratio'] = beta_params
            else:
                normal_params = SizeDistributions.fit_normal(axes_ratios)
                if normal_params:
                    ued_params['axes_ratio'] = normal_params

        # 统计信息
        ued_params['n_discontinuities'] = len(discontinuity_sets)

        return ued_params
