# 依赖：numpy, scipy, matplotlib（全部示例都能在浏览器中运行，不需要 nilearn）
# 数据：所有单元都用 numpy 生成模拟数据（模拟数据，仅用于演示方法，不代表真实人脑）。
# 采样参数仿照 nilearn 的发育 fMRI 示例数据：TR = 2 s，每次扫描 168 个时间点；
# 分类与组间比较的样本仿照其 40 人子集：儿童 31 人、成人 9 人。
# 真实数据上的完整流程（NiftiLabelsMasker → ConnectivityMeasure → NetworkX → 组间比较与分类）
# 需要 nilearn 读取 NIfTI 影像，见知识页“从 4D 影像到连接矩阵”和“组间比较与预测建模的统计陷阱”。
# 每个单元可以独立运行。

# %% 示例：双伽马 HRF 与刺激卷积——组块设计和事件相关设计的预测响应
# 用 SPM 的典型 HRF：h(t) = Gamma(t; 6, 1) - Gamma(t; 16, 1) / 6，先在 0.1 s 的细网格上与刺激序列卷积，
# 再每隔一个 TR 取样，得到设计矩阵里的一列。
# 输出解读：HRF 约 5 s 达峰、约 15.7 s 下冲最低；组块设计的预测响应是平滑、滞后的“方波”，
# 间隔很近的事件响应会线性叠加。两个事件相隔 4 s 时，叠加后的峰值远高于单个事件。
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gamma

dt = 0.1                                   # 细网格步长（s）
t_h = np.arange(0, 32, dt)
hrf = gamma.pdf(t_h, 6) - gamma.pdf(t_h, 16) / 6
hrf /= hrf.sum()                           # 归一化：单位面积，卷积后组块平台约为 1

i_peak, i_min = hrf.argmax(), hrf.argmin()
print(f"HRF 峰值时间 {t_h[i_peak]:.1f} s，下冲最低点 {t_h[i_min]:.1f} s，"
      f"下冲/峰值 = {-hrf[i_min] / hrf[i_peak]:.3f}")

T, TR = 168, 2.0
t = np.arange(0, T * TR, dt)
step = int(round(TR / dt))
block = ((t % 60) >= 30).astype(float)     # 30 s 休息、30 s 任务交替
rng = np.random.default_rng(1)
onsets = np.cumsum(rng.uniform(4, 12, 40))  # 事件相关：间隔 4–12 s 的 1 s 短刺激
onsets = onsets[onsets < T * TR - 20]
events = np.zeros_like(t)
for o in onsets:
    events[(t >= o) & (t < o + 1)] = 1.0

x_block = np.convolve(block, hrf)[:len(t)]
x_event = np.convolve(events, hrf)[:len(t)]
frame_times = t[::step]
print("设计矩阵中这两列的长度：", len(x_block[::step]), len(x_event[::step]), "（= 时间点数）")

# 线性叠加：相隔 4 s 的两个事件
one = np.zeros_like(t); one[(t >= 20) & (t < 21)] = 1
two = one.copy(); two[(t >= 24) & (t < 25)] = 1
r1, r2 = np.convolve(one, hrf)[:len(t)], np.convolve(two, hrf)[:len(t)]
print(f"单个事件峰值 {r1.max():.4f}，两个事件（相隔 4 s）峰值 {r2.max():.4f}，"
      f"比值 {r2.max() / r1.max():.2f}")

fig, ax = plt.subplots(3, 1, figsize=(8, 7))
ax[0].plot(t_h, hrf, color="k")
ax[0].axhline(0, color="gray", lw=0.5)
ax[0].set_title("Canonical double-gamma HRF (SPM parameters)")
ax[0].set_xlabel("time (s)")
ax[1].fill_between(t, 0, block * x_block.max(), color="0.85", label="block on")
ax[1].plot(t, x_block, color="C0", label="predicted BOLD")
ax[1].plot(frame_times, x_block[::step], ".", color="C3", ms=3, label="sampled every TR")
ax[1].set_title("Block design convolved with the HRF")
ax[1].legend(loc="upper right", fontsize=8)
ax[2].vlines(onsets, 0, x_event.max(), color="0.7", lw=0.8)
ax[2].plot(t, x_event, color="C2")
ax[2].set_title("Event-related design: responses overlap and add up")
ax[2].set_xlabel("time (s)")
fig.tight_layout()
plt.show()

# %% 示例：GLM 的最小二乘估计、对比 t 值，以及忽略自相关的代价
# 设计矩阵 X = [组块回归量, 常数, 线性漂移]，对比 c = [1, 0, 0]。
# 第一部分：一个“激活体素”，用 OLS 估计 beta 与 t。
# 第二部分：在没有任何激活的 AR(1) 噪声上模拟 4000 个体素，比较 OLS 与预白化（用残差估计 phi）
# 在 |t| > t_0.975 时的假阳性率。名义水平是 5%。
# 输出解读：phi = 0 时两者都接近 5%；phi 越大，OLS 低估方差，假阳性率越高；
# 预白化把它拉回 5% 附近（phi 由 OLS 残差估计，有偏差，所以仍略高于 5%）。
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gamma, t as tdist

rng = np.random.default_rng(0)
T, TR, dt = 168, 2.0, 0.1
t_h = np.arange(0, 32, dt)
hrf = gamma.pdf(t_h, 6) - gamma.pdf(t_h, 16) / 6
hrf /= hrf.sum()
tt = np.arange(0, T * TR, dt)
x = np.convolve(((tt % 80) >= 40).astype(float), hrf)[:len(tt)][::int(TR / dt)]
X = np.column_stack([x, np.ones(T), np.linspace(-1, 1, T)])
c = np.array([1.0, 0.0, 0.0])
dof = T - X.shape[1]
XtX_inv = np.linalg.inv(X.T @ X)

def ar1_noise(phi, n):
    e = rng.standard_normal((T, n))
    out = np.empty_like(e)
    out[0] = e[0] / np.sqrt(1 - phi ** 2)
    for k in range(1, T):
        out[k] = phi * out[k - 1] + e[k]
    return out

# 一个激活体素：真实 beta = 1，噪声 AR(1)，phi = 0.3
y = 1.0 * x + 100 + ar1_noise(0.3, 1)[:, 0]
b = XtX_inv @ X.T @ y
res = y - X @ b
s2 = res @ res / dof
t_val = c @ b / np.sqrt(s2 * c @ XtX_inv @ c)
print(f"激活体素：beta_task = {b[0]:.2f}，t = {t_val:.1f}（自由度 {dof}）")

def t_stats(Y, prewhiten):
    out = np.empty(Y.shape[1])
    B = np.linalg.lstsq(X, Y, rcond=None)[0]
    R = Y - X @ B
    phis = (R[1:] * R[:-1]).sum(0) / (R[:-1] ** 2).sum(0)
    for j in range(Y.shape[1]):
        Xw, yw = X, Y[:, j]
        if prewhiten:                       # W: 首行乘 sqrt(1-phi^2)，其余行 y_t - phi*y_{t-1}
            p = phis[j]
            Xw = np.vstack([X[:1] * np.sqrt(1 - p ** 2), X[1:] - p * X[:-1]])
            yw = np.r_[yw[:1] * np.sqrt(1 - p ** 2), yw[1:] - p * yw[:-1]]
        G = np.linalg.inv(Xw.T @ Xw)
        bw = G @ Xw.T @ yw
        rw = yw - Xw @ bw
        out[j] = c @ bw / np.sqrt(rw @ rw / dof * c @ G @ c)
    return out

crit = tdist.ppf(0.975, dof)
rows = []
for phi in [0.0, 0.3, 0.5]:
    Y = ar1_noise(phi, 4000)
    fpr_ols = np.mean(np.abs(t_stats(Y, False)) > crit)
    fpr_pw = np.mean(np.abs(t_stats(Y, True)) > crit)
    rows.append((phi, fpr_ols, fpr_pw))
    print(f"phi = {phi:.1f}：OLS 假阳性率 {fpr_ols:.3f}，预白化后 {fpr_pw:.3f}")

w = 0.35
ph = np.arange(len(rows))
plt.bar(ph - w / 2, [r[1] for r in rows], w, label="OLS (ignores autocorrelation)")
plt.bar(ph + w / 2, [r[2] for r in rows], w, label="AR(1) prewhitening")
plt.axhline(0.05, color="k", ls="--", lw=1, label="nominal 0.05")
plt.xticks(ph, [f"phi={r[0]}" for r in rows])
plt.ylabel("false-positive rate")
plt.title("Null voxels: ignoring AR(1) noise inflates t statistics")
plt.legend(fontsize=8)
plt.show()

# %% 示例：由头动参数计算帧位移 FD、DVARS 与 scrubbing 时间掩膜
# 模拟 6 个刚体参数（平移 mm、旋转 rad，与 fMRIPrep 的单位相同）和 500 个“体素”的信号，
# 其中第 60、61、110 和 140–143 帧有突发头动。
# FD_t = |dx|+|dy|+|dz| + 50·(|da|+|db|+|dg|)（Power 等 2012，旋转换算成 50 mm 球面上的弧长）；
# DVARS_t = 相邻两帧全脑强度差的均方根；这里用“DVARS / 中位数”近似标准化 DVARS。
# 规则一（nilearn scrubbing 预设）：FD > 0.5 mm 或标准化 DVARS > 1.5 的帧剔除，再剔除短于 5 帧的残余片段；
# 规则二（Power 2012 原文）：标记帧之外再加前 1 帧、后 2 帧。输出两种规则下保留的帧数。
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(3)
T = 168
trans = np.cumsum(rng.normal(0, 0.02, (T, 3)), axis=0)          # mm，缓慢漂移
rot = np.cumsum(rng.normal(0, 0.0003, (T, 3)), axis=0)          # rad
for k, size in [(60, 0.6), (61, -0.5), (110, 0.4), (140, 0.5), (141, -0.3), (142, 0.4), (143, -0.4)]:
    trans[k:, 0] += size                                        # 突发平移
    rot[k:, 1] += size / 100                                    # 伴随的转动

d = np.abs(np.diff(np.column_stack([trans, rot]), axis=0))
fd = np.r_[0.0, d[:, :3].sum(1) + 50 * d[:, 3:].sum(1)]
print(f"0.01 rad 的转动相当于 {50 * 0.01:.1f} mm 的位移")

V = 500
signal = rng.standard_normal((T, V))
spike = np.r_[0.0, np.linalg.norm(np.diff(np.column_stack([trans, rot * 50]), axis=0), axis=1)]
signal += 4 * spike[:, None] * rng.standard_normal(V)           # 头动造成的全脑强度跳变
dvars = np.r_[np.nan, np.sqrt((np.diff(signal, axis=0) ** 2).mean(1))]
std_dvars = dvars / np.nanmedian(dvars)

def censor(bad, min_seg=5):
    keep = ~bad
    if bad.any():
        edges = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0]))
        for s, e in zip(edges[::2], edges[1::2]):
            if e - s < min_seg:
                keep[s:e] = False
    return keep

bad = (fd > 0.5) | (np.nan_to_num(std_dvars) > 1.5)
keep_nilearn = censor(bad.copy())
power = bad.copy()
for k in np.flatnonzero(bad):
    power[max(k - 1, 0):k + 3] = True                           # 前 1 帧、后 2 帧
keep_power = ~power
print("超过阈值的帧：", np.flatnonzero(bad).tolist())
print(f"规则一保留 {keep_nilearn.sum()} 帧，规则二保留 {keep_power.sum()} 帧（共 {T} 帧）")
print(f"平均 FD = {fd.mean():.3f} mm，FD > 0.2 mm 的帧占 {np.mean(fd > 0.2):.0%}")

fig, ax = plt.subplots(2, 1, figsize=(8, 5), sharex=True)
ax[0].plot(fd, color="k", lw=1)
ax[0].axhline(0.5, color="C3", ls="--", lw=1)
ax[0].set_ylabel("FD (mm)")
ax[0].set_title("Framewise displacement and standardized DVARS")
ax[1].plot(std_dvars, color="C0", lw=1)
ax[1].axhline(1.5, color="C3", ls="--", lw=1)
ax[1].set_ylabel("DVARS / median")
for a in ax:
    for k in np.flatnonzero(~keep_nilearn):
        a.axvspan(k - 0.5, k + 0.5, color="C3", alpha=0.15, lw=0)
ax[1].set_xlabel("frame (shaded: censored by the nilearn-style rule)")
fig.tight_layout()
plt.show()

# %% 示例：混杂回归是投影——滤波与回归的顺序为什么重要
# 混杂回归：e = (I - C(C'C)^{-1}C') y = P y，P 是到混杂子空间正交补上的投影（P = P'，P P = P）。
# 把理想带通滤波（0.01–0.08 Hz）也写成一个投影矩阵 F（傅里叶正弦/余弦基张成的子空间）。
# 比较三种做法：A 先回归后滤波 F P y；B 先滤波、再对未滤波的混杂变量回归 P F y（Hallquist 等 2013 批评的做法）；
# C 对数据和混杂变量做同样的滤波后再回归（nilearn signal.clean 的做法）。
# 输出解读：B 把混杂变量的高频成分重新带回已经滤掉的频段；A 的结果又与滤波后的混杂变量相关；
# 只有 C 同时满足“在通带内”和“与滤波后的混杂变量正交”。
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(7)
T, TR = 168, 2.0
tt = np.arange(T) * TR
freqs = np.arange(1, T // 2) / (T * TR)
band = freqs[(freqs >= 0.01) & (freqs <= 0.08)]
B = np.column_stack([f(2 * np.pi * fr * tt) for fr in band for f in (np.cos, np.sin)])
F = B @ np.linalg.pinv(B)                                       # 通带投影（理想滤波）
print(f"通带内的正弦/余弦基共 {B.shape[1]} 个：带通后只剩约 {B.shape[1]} 个自由度（原有 {T} 个时间点）")

def proj_out(C):
    return np.eye(T) - C @ np.linalg.pinv(C)

neural = F @ rng.standard_normal(T)                             # 只含通带成分的“神经”信号
C = np.column_stack([np.cumsum(rng.standard_normal(T)) * 0.3,   # 慢漂移样的头动参数
                     rng.standard_normal(T)])                   # 宽频的头动导数
y = neural + C @ np.array([1.0, 1.5]) + 0.2 * rng.standard_normal(T)

P = proj_out(C)
print("P 是投影：||PP - P|| =", f"{np.linalg.norm(P @ P - P):.1e}",
      "；F 与 P 不可交换：||FP - PF|| =", f"{np.linalg.norm(F @ P - P @ F):.2f}")

A = F @ P @ y                      # 先回归，后滤波
Bv = P @ F @ y                     # 先滤波，再用未滤波的混杂变量回归
Cv = proj_out(F @ C) @ F @ y       # 数据与混杂变量同样滤波后再回归
FC = F @ C
for name, e in [("A 先回归后滤波", A), ("B 只滤数据", Bv), ("C 同时滤波（正交）", Cv)]:
    out_band = np.linalg.norm(e - F @ e) ** 2 / np.linalg.norm(e) ** 2
    corr_c = np.abs(np.corrcoef(np.column_stack([e, FC]).T)[0, 1:]).max()
    r_true = np.corrcoef(e, neural)[0, 1]
    print(f"{name:12s} 通带外能量占比 {out_band:6.1%}  与滤波后混杂变量的最大 |r| {corr_c:.3f}  "
          f"与真实信号的 r {r_true:.3f}")

spec = lambda v: np.abs(np.fft.rfft(v - v.mean())) ** 2
fr = np.fft.rfftfreq(T, TR)
plt.semilogy(fr, spec(Bv) + 1e-6, label="B: filter data only", color="C3")
plt.semilogy(fr, spec(Cv) + 1e-6, label="C: filter data and confounds", color="C0")
plt.axvspan(0.01, 0.08, color="0.9", label="pass band")
plt.xlabel("frequency (Hz)")
plt.ylabel("power")
plt.title("Unfiltered regressors put noise back outside the pass band")
plt.legend(fontsize=8)
plt.show()

# %% 示例：头动伪迹的距离依赖与 QC-FC——回归与剔除坏帧前后
# 模拟 60 名被试、60 个脑区（随机分布在半径 70 mm 的球内），每人的平均头动不同。
# 头动只在约 15% 的帧里发生（6 个参数的突发变化 D），在脑区上造成空间平滑的伪迹：
# 一部分与 D 成线性关系（回归头动参数可以去掉），一部分与 |D| 成正比（线性回归去不掉）。
# QC-FC：每条边在被试间的 Fisher z 连接值与平均 FD 的相关；再看它与脑区间距离的秩相关。
# 输出解读：不处理时 |QC-FC| 大，并且距离越近 QC-FC 越大（秩相关为负）；回归头动参数后减弱但仍残留；
# 再剔除 FD > 0.5 mm 的帧后，|QC-FC| 中位数降到零假设下的期望值 0.6745/sqrt(n-1) ≈ 0.088 附近。
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

rng = np.random.default_rng(11)
n_sub, n_roi, T, q = 60, 60, 168, 0.15
xyz = rng.normal(size=(n_roi, 3))
xyz = 70 * xyz / np.linalg.norm(xyz, axis=1, keepdims=True) * rng.uniform(0, 1, (n_roi, 1)) ** (1 / 3)
dist = np.linalg.norm(xyz[:, None] - xyz[None], axis=-1)
iu = np.triu_indices(n_roi, 1)
L = np.linalg.cholesky(0.3 * np.exp(-dist / 40) + 0.7 * np.eye(n_roi))   # 真实连接随距离衰减
smooth_map = lambda: np.exp(-np.linalg.norm(xyz - xyz[rng.integers(n_roi)], axis=1) / 30)

Z = {"no denoising": [], "regress motion": [], "regress + censor": []}
fd_mean = []
for f in rng.lognormal(np.log(0.25), 0.5, n_sub):
    X = rng.standard_normal((T, n_roi)) @ L.T
    spike = rng.random(T) < q
    D = np.where(spike[:, None], rng.normal(0, f / (q * 4.8), (T, 6)), 0.0)  # 头动参数的帧间变化
    fd = np.abs(D).sum(1)
    fd_mean.append(fd.mean())
    W = np.array([smooth_map() * rng.choice([-1, 1]) for _ in range(6)])
    W2 = np.array([smooth_map() for _ in range(6)])
    X = X + 1.5 * D @ W + 1.0 * np.abs(D) @ W2
    C = np.column_stack([np.ones(T), D + 0.02 * rng.standard_normal((T, 6))])
    R = X - C @ np.linalg.lstsq(C, X, rcond=None)[0]
    keep = fd <= 0.5
    for k, M in zip(Z, (X, R, R[keep])):
        Z[k].append(np.arctanh(np.corrcoef(M.T)[iu]))
fd_mean = np.array(fd_mean)

fig, ax = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
for k, (name, z) in enumerate(Z.items()):
    z = np.array(z)
    zc, fc_ = z - z.mean(0), fd_mean - fd_mean.mean()
    qcfc = (zc * fc_[:, None]).sum(0) / np.sqrt((zc ** 2).sum(0) * (fc_ ** 2).sum())
    rho = spearmanr(qcfc, dist[iu])[0]
    print(f"{name:17s} |QC-FC| 中位数 {np.median(np.abs(qcfc)):.3f}，与距离的秩相关 {rho:+.2f}")
    ax[k].scatter(dist[iu], qcfc, s=3, alpha=0.4)
    ax[k].axhline(0, color="k", lw=0.5)
    ax[k].set_title(f"{name}: rho = {rho:+.2f}", fontsize=10)
    ax[k].set_xlabel("inter-regional distance (mm)")
ax[0].set_ylabel("QC-FC correlation")
print(f"零假设下 |r| 的中位数约 {0.6745 / np.sqrt(n_sub - 1):.3f}")
fig.tight_layout()
plt.show()

# %% 示例：类别不平衡时，准确率、平衡准确率与多数类基线
# 仿照 40 人样本（31 名儿童、9 名成人），每人 300 维“连接特征”，两组只在 20 维上有微弱差异。
# 分类器用最近类中心（不依赖第三方库），评估用手写的分层 5 折交叉验证，并重复 20 次不同的随机切分。
# 平衡准确率 = (敏感度 + 特异度) / 2；“全猜多数类”的准确率是 31/40 = 0.78，平衡准确率是 0.5。
# 输出解读：普通准确率被多数类基线托高，平衡准确率更接近模型真实的区分能力；
# 同一数据不同的随机切分，平衡准确率可以相差 0.1 以上——小样本的误差棒很宽。
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(5)
n1, n0, p = 31, 9, 300
y = np.r_[np.ones(n1, int), np.zeros(n0, int)]
X = rng.standard_normal((n1 + n0, p))
X[y == 0, :20] += 0.6                                           # 弱的真实组间差异

def stratified_folds(y, k, rng):
    folds = [[] for _ in range(k)]
    for cls in np.unique(y):
        idx = rng.permutation(np.flatnonzero(y == cls))
        for j, i in enumerate(idx):
            folds[j % k].append(i)
    return [np.array(f) for f in folds]

def nearest_centroid(Xtr, ytr, Xte):
    mu1, mu0 = Xtr[ytr == 1].mean(0), Xtr[ytr == 0].mean(0)
    return (((Xte - mu1) ** 2).sum(1) < ((Xte - mu0) ** 2).sum(1)).astype(int)

def scores(y_true, y_pred):
    acc = np.mean(y_true == y_pred)
    sens = np.mean(y_pred[y_true == 1] == 1)
    spec = np.mean(y_pred[y_true == 0] == 0)
    return acc, (sens + spec) / 2

base = scores(y, np.ones_like(y))
print(f"全猜“儿童”：准确率 {base[0]:.2f}，平衡准确率 {base[1]:.2f}")
res = []
for rep in range(20):
    pred = np.empty_like(y)
    for te in stratified_folds(y, 5, np.random.default_rng(rep)):
        tr = np.setdiff1d(np.arange(len(y)), te)
        pred[te] = nearest_centroid(X[tr], y[tr], X[te])
    res.append(scores(y, pred))
res = np.array(res)
print(f"最近类中心，20 次重复 5 折：准确率 {res[:, 0].mean():.2f}，"
      f"平衡准确率 {res[:, 1].mean():.2f}（范围 {res[:, 1].min():.2f}–{res[:, 1].max():.2f}）")

plt.hist(res[:, 1], bins=8, color="C0", alpha=0.7, label="balanced accuracy, 20 CV repeats")
plt.axvline(base[0], color="C3", ls="--", label="accuracy of 'always child' = 0.78")
plt.axvline(0.5, color="k", ls=":", label="chance for balanced accuracy")
plt.xlabel("score")
plt.legend(fontsize=8)
plt.title("Same data, different random splits")
plt.show()

# %% 示例：信息泄漏——按 run 分组的交叉验证与在交叉验证之外做特征选择
# 第一部分：6 个 run，每个 run 40 个时间点，标签 A/B 每 10 个时间点交替（组块设计）；
# 体素信号是 AR(1) 噪声（phi = 0.9），与标签毫无关系。用 1-近邻分类：
# 随机打乱切分时，测试点的“时间邻居”就在训练集里，准确率虚高；留一 run 交叉验证回到约 0.5。
# 第二部分：40 个样本、5000 个纯噪声特征、随机标签。先在全部样本上挑出组间差异最大的 20 个特征
# 再做交叉验证（错误），与在每一折的训练集里挑特征（正确）比较。
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(2)
n_run, per_run, n_vox = 6, 40, 50
labels = np.tile(np.repeat([0, 1, 0, 1], 10), n_run)
runs = np.repeat(np.arange(n_run), per_run)

def simulate_runs():
    X = np.empty((n_run * per_run, n_vox))
    for r in range(n_run):
        e = rng.standard_normal((per_run, n_vox))
        for k in range(1, per_run):
            e[k] = 0.9 * e[k - 1] + np.sqrt(1 - 0.81) * e[k]
        X[runs == r] = e
    return X

def one_nn(Xtr, ytr, Xte):
    d = ((Xte[:, None, :] - Xtr[None]) ** 2).sum(-1)
    return ytr[d.argmin(1)]

def cv_acc(X, folds):
    pred = np.empty_like(labels)
    for te in folds:
        tr = np.setdiff1d(np.arange(len(labels)), te)
        pred[te] = one_nn(X[tr], labels[tr], X[te])
    return np.mean(pred == labels)

rand_s, run_s = [], []
for rep in range(10):                                           # 10 套独立模拟数据取平均
    X = simulate_runs()
    rand_s.append(cv_acc(X, np.array_split(rng.permutation(len(labels)), 6)))
    run_s.append(cv_acc(X, [np.flatnonzero(runs == r) for r in range(n_run)]))
acc_random, acc_run = np.mean(rand_s), np.mean(run_s)
print(f"随机 6 折：{acc_random:.2f}；留一 run：{acc_run:.2f}"
      f"（范围 {min(run_s):.2f}–{max(run_s):.2f}；数据中没有任何真实信号）")

n, p, k = 40, 5000, 20
outside, inside = [], []
for rep in range(30):
    Xn = rng.standard_normal((n, p))
    yn = rng.permutation(np.r_[np.ones(20, int), np.zeros(20, int)])
    tstat = lambda A, b: np.abs(A[b == 1].mean(0) - A[b == 0].mean(0))
    sel_all = np.argsort(tstat(Xn, yn))[-k:]                    # 错误：用了全部样本的标签
    folds = np.array_split(rng.permutation(n), 5)
    pa = np.empty(n, int); pb = np.empty(n, int)
    for te in folds:
        tr = np.setdiff1d(np.arange(n), te)
        cen = lambda A, b: (A[b == 1].mean(0), A[b == 0].mean(0))
        m1, m0 = cen(Xn[tr][:, sel_all], yn[tr])
        Z = Xn[te][:, sel_all]
        pa[te] = (((Z - m1) ** 2).sum(1) < ((Z - m0) ** 2).sum(1))
        sel_tr = np.argsort(tstat(Xn[tr], yn[tr]))[-k:]          # 正确：只用训练折
        m1, m0 = cen(Xn[tr][:, sel_tr], yn[tr])
        Z = Xn[te][:, sel_tr]
        pb[te] = (((Z - m1) ** 2).sum(1) < ((Z - m0) ** 2).sum(1))
    outside.append(np.mean(pa == yn)); inside.append(np.mean(pb == yn))
print(f"随机标签：在交叉验证外选特征 {np.mean(outside):.2f}，在交叉验证内选特征 {np.mean(inside):.2f}")

names = ["random split", "leave-one-run-out", "selection outside CV", "selection inside CV"]
vals = [acc_random, acc_run, np.mean(outside), np.mean(inside)]
plt.bar(names, vals, color=["C3", "C0", "C3", "C0"])
plt.axhline(0.5, color="k", ls="--", lw=1)
plt.ylabel("cross-validated accuracy")
plt.xticks(rotation=15, fontsize=8)
plt.title("No true signal anywhere: red bars are leakage")
plt.show()

# %% 示例：逐边 GLM（头动作协变量）与 Benjamini–Hochberg FDR
# 模拟 40 名被试（31 儿童 + 9 成人）、4950 条边的 Fisher z 连接值：
# 前 50 条边有真实的组间差异；另有 1500 条边只受平均 FD 影响（头动伪迹），而儿童的 FD 更大。
# 比较“只放组别”的两样本 t 检验与“组别 + 平均 FD”的一般线性模型；手写 BH 并与 scipy 的结果核对。
# 输出解读：不放 FD 时，数百条“只受头动影响”的边被判为组间差异，九成发现是假的；放入 FD 后假发现消失，
# 但真实差异也只剩几条被检出——组别与 FD 相关（r 约 0.5），控制 FD 会吃掉一部分真实的组别效应。
# 这说明组间头动差异最好在设计阶段（匹配、被试水平去噪）解决，而不是只靠组水平协变量。
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

rng = np.random.default_rng(4)
n1, n0, E = 31, 9, 4950
g = np.r_[np.ones(n1), np.zeros(n0)]
fd = np.where(g == 1, rng.lognormal(np.log(0.4), 0.4, n1 + n0), rng.lognormal(np.log(0.18), 0.3, n1 + n0))
Z = 0.15 * rng.standard_normal((n1 + n0, E))
true = np.zeros(E, bool); true[:50] = True
Z[:, :50] += 0.2 * g[:, None]                                   # 真实组间差异
Z[:, 1000:2500] += 0.15 * (fd - fd.mean())[:, None] / fd.std()  # 头动伪迹：与组别无关，只与 FD 有关

def edgewise_glm(Z, D, col=1):
    b, rss, *_ = np.linalg.lstsq(D, Z, rcond=None)
    dof = D.shape[0] - D.shape[1]
    t = b[col] / np.sqrt(rss / dof * np.linalg.inv(D.T @ D)[col, col])
    return 2 * stats.t.sf(np.abs(t), dof)

def bh(p, q=0.05):
    """Benjamini–Hochberg：返回调整后的 p 值（q 值）。"""
    m = len(p)
    o = np.argsort(p)
    adj = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    out = np.empty(m); out[o] = np.minimum(adj, 1)
    return out

print(f"平均 FD：儿童 {fd[g == 1].mean():.2f} mm，成人 {fd[g == 0].mean():.2f} mm，"
      f"组别与 FD 的相关 r = {np.corrcoef(g, fd)[0, 1]:.2f}")
ones = np.ones_like(g)
for name, D in [("仅组别", np.column_stack([ones, g])),
                ("组别 + 平均 FD", np.column_stack([ones, g, fd]))]:
    p = edgewise_glm(Z, D)
    q = bh(p)
    assert np.allclose(q, stats.false_discovery_control(p))   # 与 scipy 的 BH 一致
    hit = q < 0.05
    print(f"{name}：发现 {hit.sum()} 条，其中真实差异 {np.sum(hit & true)} 条，"
          f"假发现 {np.sum(hit & ~true)} 条（假发现比例 {np.sum(hit & ~true) / max(hit.sum(), 1):.0%}）")

p = np.sort(edgewise_glm(Z, np.column_stack([ones, g, fd])))
k = np.arange(1, E + 1)
plt.loglog(k, p, ".", ms=2, label="sorted p-values (group + FD)")
plt.loglog(k, 0.05 * k / E, "C3", label="BH line: q k / m")
plt.xlabel("rank k")
plt.ylabel("p-value")
plt.title("Benjamini-Hochberg step-up procedure")
plt.legend(fontsize=8)
plt.show()
