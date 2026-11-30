# %% [markdown]
# # 儿童与成人观看动画短片时的功能连接组：头动质控、去噪、模块与组间差异
#
# 本案例用一份真实的、经 fMRIPrep 预处理的公开 fMRI 数据，把[fMRI 数据与脑网络分析实践](fmri-data-practice.html)专题的流程完整走一遍：先检查头动并剔帧、排除被试，再比较几种去噪方案对功能连接的影响（QC-FC），然后构建功能网络、计算模块与整合指标，与相位随机化替代数据和度保持随机网络比较，最后在控制头动的前提下比较儿童与成人。重点不在得出一个“发育结论”，而在看清每一个分析选择怎样改变结果。
#
# **1. 数据来源**
#
# - 数据集：OpenNeuro ds000228，“MRI data of 3-12 year old children and adults during viewing of a short animated film”（Richardson、Lisandrelli、Riobueno-Naylor 与 Saxe），公有领域发布（当前快照 1.1.1 标为 CC0，早期快照标为 ODC PDDL）；引用 Richardson 等（2018），*Nat Commun* 9:1027，doi:[10.1038/s41467-018-03399-2](https://doi.org/10.1038/s41467-018-03399-2)。
# - 采集（据数据集说明）：3T Siemens Trio，被试观看 5.6 分钟的皮克斯动画短片 *Partly Cloudy*，没有任务，只要求静躺观看；前 10 s 为黑屏。每人 168 个时间点，TR = 2 s。这是**自然观影态**，不是静息态（见[任务态、静息态与自然观影](fmri-data-practice.task-rest-naturalistic.html)）。
# - 预处理：使用 nilearn 团队用 fMRIPrep 1.3.0.post2 预处理、再降采样到 4 mm 的教学版本（OSF 项目 “MAIN Nilearn tutorial data”，https://osf.io/5hju4/ ，CC BY 4.0），即 `nilearn.datasets.fetch_development_fmri` 返回的数据。nilearn 按全体 155 人（儿童 122、成人 33）的比例，取编号最前的 31 名儿童与 9 名成人，共 40 人；这 31 名儿童都是 3–4 岁。
# - 节点：Schaefer 等（2018）100 区、7 网络图谱（CBIG 仓库，MIT 许可证）。每个脑区取掩膜内体素的平均信号，换算成相对其时间均值的百分比信号变化；**没有做任何去噪**。头动参数、帧位移（FD）以及白质、脑脊液和全脑平均信号取自 fMRIPrep 的混杂变量表。文件与提取脚本见 `data/SOURCES.md`，下载日期 2026-11-29。
#
# %% [markdown]
# ## 2. 读入与清洗
#
# 先核对文件的结构，再做三件事：（1）由 6 个头动参数重算 FD（Power 等, 2012；旋转按 50 mm 半径换算），与 fMRIPrep 的结果核对；（2）看头动是否真的改变信号——高头动被试的全脑信号跳变是否与 FD 同步；（3）剔帧并按事先定好的规则排除被试：删去 FD > 0.5 mm 的帧及其前后各一帧；平均 FD > 0.5 mm 或保留帧不足 50% 的被试不进入分析。
#
# %%
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from math import comb
from scipy import stats

ts = pd.read_csv("data/devfmri_schaefer100_ts.csv")
conf = pd.read_csv("data/devfmri_confounds.csv")
part = pd.read_csv("data/devfmri_participants.csv")
nodes = pd.read_csv("data/devfmri_schaefer100_nodes.csv")
subs = part["participant_id"].tolist()
n_sub, T, N = len(subs), 168, 100
assert ts["participant_id"].unique().tolist() == subs and conf["participant_id"].unique().tolist() == subs
assert list(ts.columns[2:]) == nodes["name"].tolist(), "时间序列的列与节点表顺序不一致"
BOLD = ts.iloc[:, 2:].to_numpy().reshape(n_sub, T, N)
motion = conf[["trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z"]].to_numpy().reshape(n_sub, T, 6)
phys = conf[["white_matter", "csf"]].to_numpy().reshape(n_sub, T, 2)
gsig = conf["global_signal"].to_numpy().reshape(n_sub, T)
fd_given = conf["framewise_displacement"].to_numpy().reshape(n_sub, T)
child = (part["group"] == "child").to_numpy()
print("被试 %d 人：儿童 %d（%.1f–%.1f 岁），成人 %d（%.0f–%.0f 岁）"
      % (n_sub, child.sum(), part.age[child].min(), part.age[child].max(), (~child).sum(), part.age[~child].min(), part.age[~child].max()))
print("缺失值：时间序列 %d，混杂变量 %d" % (ts.isna().sum().sum(), conf.isna().sum().sum()))

d = np.abs(np.diff(motion, axis=1))
d[:, :, 3:] *= 50.0
fd = np.concatenate([np.zeros((n_sub, 1)), d.sum(axis=2)], axis=1)
print("重算 FD 与 fMRIPrep 的最大差 %.4f mm" % np.abs(fd - fd_given).max())
mean_fd = fd.mean(axis=1)
print("平均 FD：儿童 %.3f ± %.3f mm，成人 %.3f ± %.3f mm；方差齐性 t 检验 p = %.2f，Mann–Whitney p = %.2f"
      % (mean_fd[child].mean(), mean_fd[child].std(ddof=1), mean_fd[~child].mean(), mean_fd[~child].std(ddof=1),
         stats.ttest_ind(mean_fd[child], mean_fd[~child]).pvalue, stats.mannwhitneyu(mean_fd[child], mean_fd[~child]).pvalue))

# 头动是否改变信号：脑区平均信号的逐帧变化（类似 DVARS）与 FD 的相关
dv = np.sqrt((np.diff(BOLD, axis=1) ** 2).mean(axis=2))
r_dv = np.array([np.corrcoef(fd[s, 1:], dv[s])[0, 1] for s in range(n_sub)])
print("每人逐帧信号变化与 FD 的相关：中位数 %.2f（范围 %.2f–%.2f）" % (np.median(r_dv), r_dv.min(), r_dv.max()))

bad = fd_given > 0.5
drop = bad.copy()
drop[:, :-1] |= bad[:, 1:]
drop[:, 1:] |= bad[:, :-1]
keep = ~drop
frac = keep.mean(axis=1)
use = (fd_given.mean(axis=1) <= 0.5) & (frac >= 0.5)
sub_use = np.where(use)[0]
print("排除 %d 人：%s" % ((~use).sum(), ", ".join("%s（%s，平均 FD %.2f，保留 %.0f%%）"
      % (subs[s], part.group[s], mean_fd[s], 100 * frac[s]) for s in np.where(~use)[0])))
print("进入分析 %d 人：儿童 %d，成人 %d；保留帧比例中位数 %.2f（最低 %.2f）"
      % (use.sum(), (use & child).sum(), (use & ~child).sum(), np.median(frac[use]), frac[use].min()))
print("排除后平均 FD：儿童 %.3f mm，成人 %.3f mm" % (mean_fd[use & child].mean(), mean_fd[use & ~child].mean()))

# %% [markdown]
# 重算的 FD 与 fMRIPrep 只差万分之几毫米（头动参数存储时四舍五入），说明公式和单位（平移 mm、旋转弧度）都对上了。儿童的平均 FD 更大、个体差异也大得多：3 名儿童超过 0.9 mm，而成人都在 0.55 mm 以下。两组差异在 40 人中没有达到常规显著水平，但这不是可以忽略头动的理由：只要头动与组别相关，它就可能制造组间差异。每名被试逐帧信号变化（类似 DVARS）与 FD 的相关中位数约 0.7，头动确实直接写进了信号。
#
# 排除规则让 6 人出局，其中 5 人是儿童——排除本身就在筛选“更安静的孩子”，这会限制结论能推广到哪些儿童。
#
# %% [markdown]
# ## 3. 构网：去噪方案与功能连接
#
# 对每名保留的被试，用最小二乘回归去掉混杂成分，再求残差的皮尔逊相关并做 Fisher $z$ 变换。为了看清去噪选择的影响，并行比较五种方案（都含截距与线性趋势）：
#
# | 方案 | 回归量 | 剔帧 |
# |---|---|---|
# | 0P | 无 | 否 |
# | 6P | 6 个头动参数 | 否 |
# | 24P+2P | 24 参数（头动、差分及其平方）+ 白质 + 脑脊液 | 否 |
# | 24P+2P+剔帧 | 同上 | 是（只用保留帧拟合与求相关） |
# | 24P+2P+GSR+剔帧 | 再加全脑平均信号 | 是 |
#
# 后面的网络分析采用第四种（24P+2P+剔帧），这是事先确定的主方案；其余方案用于敏感性分析。
#
# %%
iu = np.triu_indices(N, 1)
trend = np.column_stack([np.ones(T), np.linspace(-1, 1, T)])


def expand24(m):
    dv_ = np.vstack([np.zeros((1, m.shape[1])), np.diff(m, axis=0)])
    p12 = np.hstack([m, dv_])
    return np.hstack([p12, p12 ** 2])


STRATS = {
    "0P": (lambda s: trend, False),
    "6P": (lambda s: np.column_stack([trend, motion[s]]), False),
    "24P+2P": (lambda s: np.column_stack([trend, expand24(motion[s]), phys[s]]), False),
    "24P+2P+scrub": (lambda s: np.column_stack([trend, expand24(motion[s]), phys[s]]), True),
    "24P+2P+GSR+scrub": (lambda s: np.column_stack([trend, expand24(motion[s]), phys[s], gsig[s]]), True),
}


def residuals(s, strat):
    design, scrub = STRATS[strat]
    k = keep[s] if scrub else np.ones(T, bool)
    D, Y = design(s)[k], BOLD[s][k]
    return Y - D @ np.linalg.lstsq(D, Y, rcond=None)[0]


Zs = {st: np.array([np.arctanh(np.corrcoef(residuals(s, st).T)[iu]) for s in sub_use]) for st in STRATS}
MAIN = "24P+2P+scrub"
Z = Zs[MAIN]
grp = child[sub_use]
fdv = mean_fd[sub_use]
n_reg = {st: STRATS[st][0](0).shape[1] for st in STRATS}
for st in STRATS:
    print("%-17s 回归量 %2d 个；平均 FC = %.3f" % (st, n_reg[st], np.tanh(Zs[st]).mean()))

net = nodes["network"].to_numpy()
order = np.lexsort((nodes["hemi"].to_numpy(), net))
F = np.zeros((N, N))
F[iu] = np.tanh(Z.mean(axis=0))
F = F + F.T
same = (net[:, None] == net[None, :])[iu]
print("主方案组平均 FC：同一 Yeo 网络内 %.3f，网络间 %.3f" % (F[iu][same].mean(), F[iu][~same].mean()))

# %% [markdown]
# 回归掉白质和脑脊液信号后，平均 FC 从约 0.35 降到约 0.23；再加全局信号回归（GSR），平均 FC 降到约 0.02，个体层面约一半的连接变成负值——GSR 改变了相关的参照点，这些负相关不能直接解读为“拮抗”。同一 Yeo 网络内的连接明显强于网络之间，说明 100 个脑区的平均信号保留了已知的功能系统结构。
#
# %% [markdown]
# ## 4. 核心指标
#
# **(a) 数据质量：QC-FC。** 对每条边，计算被试间平均 FD 与连接强度的偏相关（控制组别，因为儿童本来就动得多），统计 $p<0.05$ 的边所占比例（理想情况约 5%）、$|r|$ 的中位数，以及 QC-FC 与脑区质心距离的 Spearman 相关（头动通常让近距离连接偏高，见[头动与去噪](fmri-data-practice.motion-denoising.html)）。同时列出每种方案下儿童与成人差异显著的边数（逐边线性模型，控制平均 FD，BH-FDR $q<0.05$）。
#
# **(b) 网络指标。** 对主方案的组平均 FC 做比例阈值（保留最强的 15% 正连接，并检查 10%、20%），计算平均聚集系数 $C$、全局效率 $E$、Louvain 模块度 $Q$（固定种子、取 10 次中最优），并用调整兰德指数（ARI）衡量模块与 Yeo 7 网络的一致程度。
#
# %%
xyz = nodes[["x", "y", "z"]].to_numpy()
dist = np.linalg.norm(xyz[:, None, :] - xyz[None, :, :], axis=2)[iu]


def partial_r(Zm, x, g):
    D = np.column_stack([np.ones(len(g)), g])
    rx = x - D @ np.linalg.lstsq(D, x, rcond=None)[0]
    RZ = Zm - D @ np.linalg.lstsq(D, Zm, rcond=None)[0]
    r = (rx @ RZ) / np.sqrt((rx ** 2).sum() * (RZ ** 2).sum(axis=0))
    n = len(g)
    return r, 2 * stats.t.sf(np.abs(r) * np.sqrt((n - 3) / (1 - r ** 2)), n - 3)


def bh(p):
    o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    out = np.empty(len(p))
    out[o] = np.minimum(q, 1)
    return out


def group_p(Zm, with_fd=True):
    cols = [np.ones(len(grp)), grp.astype(float)] + ([fdv] if with_fd else [])
    D = np.column_stack(cols)
    b = np.linalg.lstsq(D, Zm, rcond=None)[0]
    dfree = len(grp) - D.shape[1]
    se = np.sqrt(((Zm - D @ b) ** 2).sum(axis=0) / dfree * np.linalg.inv(D.T @ D)[1, 1])
    return b[1] / se, 2 * stats.t.sf(np.abs(b[1] / se), dfree)


rows = []
for st, Zm in Zs.items():
    r, p = partial_r(Zm, fdv, grp.astype(float))
    t0, p0 = group_p(Zm, with_fd=False)
    t1, p1 = group_p(Zm, with_fd=True)
    rows.append((st, np.mean(p < 0.05), r.mean(), np.median(np.abs(r)), stats.spearmanr(r, dist).statistic,
                 int((bh(p0) < 0.05).sum()), int((bh(p1) < 0.05).sum())))
qc = pd.DataFrame(rows, columns=["strategy", "QC-FC p<.05", "mean QC-FC", "median |QC-FC|", "rho(QC-FC, distance)",
                                 "group edges (no FD)", "group edges (FD cov.)"])
print(qc.round(3).to_string(index=False))
qcfc_main = partial_r(Z, fdv, grp.astype(float))[0]
qcfc_6p = partial_r(Zs["6P"], fdv, grp.astype(float))[0]


def prop_graph(Fm, density):
    w = Fm[iu]
    m = int(round(density * len(w)))
    top = np.argsort(w)[::-1][:m]
    G = nx.Graph()
    G.add_nodes_from(range(N))
    G.add_edges_from(zip(iu[0][top], iu[1][top]))
    return G


def best_louvain(G, n=10):
    parts = [nx.community.louvain_communities(G, seed=s) for s in range(n)]
    Qs = [nx.community.modularity(G, p) for p in parts]
    return parts[int(np.argmax(Qs))], max(Qs)


def ari(a, b):
    ct = pd.crosstab(a, b).to_numpy()
    s_ = sum(comb(int(x), 2) for x in ct.ravel())
    sa, sb = sum(comb(int(x), 2) for x in ct.sum(1)), sum(comb(int(x), 2) for x in ct.sum(0))
    e = sa * sb / comb(int(ct.sum()), 2)
    return (s_ - e) / ((sa + sb) / 2 - e)


def labels_of(part_):
    lab = np.zeros(N, int)
    for k, c in enumerate(sorted(part_, key=min)):
        lab[list(c)] = k
    return lab


for dens in (0.10, 0.15, 0.20):
    G = prop_graph(F, dens)
    P, Q = best_louvain(G)
    print("密度 %.2f：%d 条边，连通 %s；C = %.3f，E = %.3f，Q = %.3f，%d 个模块，与 Yeo 7 网络 ARI = %.2f"
          % (dens, G.number_of_edges(), nx.is_connected(G), nx.average_clustering(G), nx.global_efficiency(G), Q, len(P), ari(labels_of(P), net)))

G15 = prop_graph(F, 0.15)
P15, Q15 = best_louvain(G15)
lab15 = labels_of(P15)
C15, E15 = nx.average_clustering(G15), nx.global_efficiency(G15)
print("\n密度 0.15 的模块组成（每个模块中各 Yeo 网络的脑区数）：")
print(pd.crosstab(pd.Series(lab15, name="module"), pd.Series(net, name="Yeo network")).to_string())

# %% [markdown]
# QC-FC 表给出的信息比任何一个单独数字都多：
#
# - 只回归 6 个头动参数时，约 12% 的边与平均 FD 显著相关，而且距离依赖明显（近距离连接更容易随头动升高）；24 参数 + 白质 + 脑脊液 + 剔帧把显著比例降到约 5%，距离依赖基本消失，但 QC-FC 整体略偏负（均值约 −0.04），即头动大的人连接反而略弱，可能是过度校正，也可能是剩余的其他个体差异。加上 GSR 后距离依赖略小，显著比例却升到约 9%。不去噪（0P）的显著比例只有约 7%，看上去比 6P 还好，距离依赖却与 6P 一样强。单一指标会误导，要几个指标一起看。
# - 组间显著边数在不同方案之间从 0 到数百条不等。同一份数据，只换去噪方案，“儿童与成人有多少条连接不同”的答案就完全变了；这就是事先确定主方案并报告敏感性分析的原因（见[组间比较与预测建模的统计陷阱](fmri-data-practice.group-inference-pitfalls.html)）。
#
# 网络层面，三个密度下 Louvain 都给出 5 个模块，与 Yeo 7 网络部分一致（ARI 约 0.34）。密度 0.15 时：视觉网络与后部背侧注意脑区合成一个模块；躯体运动网络分成两块，分别与岛盖和背侧注意、突显网络的脑区合并；默认网络与控制网络合在一起后按前后分开——前额叶一块，颞叶、顶叶与楔前叶/后扣带一块。模块都由两半球的脑区组成，按功能系统而不是按半球划分。与 Yeo 网络的差异部分来自 100 区的粗粒度、观影刺激，以及只有 34 人。
#
# %% [markdown]
# ## 5. 与零模型比较
#
# **(a) 单条连接：相位随机化替代数据。** BOLD 信号有很强的自相关，有效自由度远小于 168，按 $1/\sqrt{T-3}$ 估计的相关系数标准误会偏小。对一名头动最小、无帧被剔的成人，把每个脑区的残差序列独立地做相位随机化（保持各自的功率谱即自相关结构，打乱脑区之间的相位关系；Theiler 等, 1992），重复 200 次，得到“没有真实耦合、但自相关相同”时相关系数的零分布；再用每次替代数据中 $|r|$ 的最大值构造控制族错误率（FWER）的阈值。
#
# **(b) 网络指标：度保持随机网络。** 对组平均网络（密度 0.15）做 Maslov–Sneppen 边交换（每条边平均交换 10 次），生成 20 个随机网络，比较 $C$、$E$、$Q$。
#
# **(c) 模块与 Yeo 网络的一致性：标签置换。** 把 Yeo 网络标签随机打乱 1000 次，得到 ARI 的零分布。
#
# %%
rng = np.random.default_rng(0)


def phase_randomize(x, rng):
    Fx = np.fft.rfft(x, axis=0)
    ph = rng.uniform(0, 2 * np.pi, size=Fx.shape)
    ph[0] = 0
    if x.shape[0] % 2 == 0:
        ph[-1] = 0
    return np.fft.irfft(Fx * np.exp(1j * ph), n=x.shape[0], axis=0)


cand = [s for s in sub_use if not child[s] and keep[s].all()]
s0 = min(cand, key=lambda s: mean_fd[s])
R0 = residuals(s0, MAIN)
r_obs = np.corrcoef(R0.T)[iu]
null_r, null_max = [], []
for _ in range(200):
    rs = np.corrcoef(phase_randomize(R0, rng).T)[iu]
    null_r.append(rs)
    null_max.append(np.abs(rs).max())
null_r = np.concatenate(null_r)
lag1 = np.median([np.corrcoef(R0[:-1, k], R0[1:, k])[0, 1] for k in range(N)])
thr_fwer = np.percentile(null_max, 95)
thr_naive = np.tanh(1.96 / np.sqrt(T - 3))
print("被试 %s（成人，平均 FD %.3f mm）：残差的滞后 1 自相关中位数 %.2f" % (subs[s0], mean_fd[s0], lag1))
print("零分布中 r 的标准差 %.3f，按独立样本估计为 %.3f；95%% 区间 [%.3f, %.3f]"
      % (null_r.std(), 1 / np.sqrt(T - 3), *np.percentile(null_r, [2.5, 97.5])))
print("|r| 超过朴素阈值 %.3f 的边 %.0f%%；超过替代数据 95%% 区间的边 %.0f%%；超过 FWER 阈值 %.3f 的边 %d 条（%.0f%%）"
      % (thr_naive, 100 * np.mean(np.abs(r_obs) > thr_naive), 100 * np.mean(np.abs(r_obs) > np.percentile(np.abs(null_r), 95)),
         thr_fwer, (np.abs(r_obs) > thr_fwer).sum(), 100 * np.mean(np.abs(r_obs) > thr_fwer)))

Cr, Er, Qr = [], [], []
for s in range(20):
    H = G15.copy()
    nx.double_edge_swap(H, nswap=10 * H.number_of_edges(), max_tries=10 ** 6, seed=100 + s)
    Cr.append(nx.average_clustering(H))
    Er.append(nx.global_efficiency(H))
    Qr.append(best_louvain(H, n=3)[1])
print("\n密度 0.15 组网络 vs 20 个度保持随机网络：")
for name, v, nv in (("C", C15, Cr), ("E", E15, Er), ("Q", Q15, Qr)):
    print("  %s = %.3f，随机 %.3f ± %.3f，比值 %.2f" % (name, v, np.mean(nv), np.std(nv), v / np.mean(nv)))

ari_obs = ari(lab15, net)
ari_null = np.array([ari(lab15, rng.permutation(net)) for _ in range(1000)])
print("模块与 Yeo 网络 ARI = %.2f；标签置换零分布 95%% 分位 %.3f，置换 p < %.3f"
      % (ari_obs, np.percentile(ari_null, 95), (1 + (ari_null >= ari_obs).sum()) / 1001))

# %% [markdown]
# 相位随机化显示，即使两个脑区毫无耦合，只因为信号自相关，相关系数的标准差也比独立样本公式大约 35%；直接用 $r$ 的 Fisher 检验会把更多边判为“显著”。即便如此，这名低头动成人的大量连接仍远超替代数据，功能连接本身是真实的结构，而不是自相关造成的假象。
#
# 组平均网络的聚集系数约为度保持随机网络的 2.6 倍，模块度约为 2.3 倍，全局效率只略低（约 0.9 倍）——典型的“高分离、整合基本保持”。模块与 Yeo 网络的一致性远超标签置换的零分布。注意零模型各自回答不同的问题：相位随机化检验“连接是否超出自相关的预期”，度保持网络检验“拓扑是否超出度序列的预期”，标签置换检验“模块与先验网络的对应是否超出偶然”。
#
# %% [markdown]
# ## 6. 组间比较与作图
#
# 每名被试的网络都按同一密度（0.15）阈值化，以免组间整体 FC 强度差异直接变成密度差异；计算 $C$、$E$、$Q$，用线性模型比较两组，先不控制、再控制平均 FD。
#
# %%
mets = []
for z in Z:
    Fi = np.zeros((N, N))
    Fi[iu] = np.tanh(z)
    Fi = Fi + Fi.T
    H = prop_graph(Fi, 0.15)
    mets.append((nx.average_clustering(H), nx.global_efficiency(H),
                 nx.community.modularity(H, nx.community.louvain_communities(H, seed=0))))
mets = np.array(mets)
for j, name in enumerate(["C", "E", "Q"]):
    t0, p0 = group_p(mets[:, [j]], with_fd=False)
    t1, p1 = group_p(mets[:, [j]], with_fd=True)
    print("%s：儿童 %.3f，成人 %.3f；不控制 FD t = %.2f，p = %.3f；控制 FD t = %.2f，p = %.3f；与平均 FD 的相关 r = %.2f"
          % (name, mets[grp, j].mean(), mets[~grp, j].mean(), t0[0], p0[0], t1[0], p1[0], np.corrcoef(mets[:, j], fdv)[0, 1]))
for name, sel in (("儿童", grp), ("成人", ~grp)):
    zz = np.tanh(Z[sel].mean(axis=0))
    print("%s：同一网络内平均 FC %.3f，网络间 %.3f" % (name, zz[same].mean(), zz[~same].mean()))

fig, ax = plt.subplots(2, 3, figsize=(15, 9))
a = ax[0, 0]
for k, (lab, sel) in enumerate((("children (3-4 y)", child), ("adults", ~child))):
    a.scatter(k + 0.07 * rng.standard_normal(sel.sum()), mean_fd[sel], s=20, c=np.where(use[sel], "C0", "C3"))
a.axhline(0.5, color="gray", ls="--")
a.set_xticks([0, 1], ["children (3-4 y)", "adults"])
a.set_ylabel("mean FD (mm)")
a.set_title("Head motion (red = excluded)")
a = ax[0, 1]
im = a.imshow(F[np.ix_(order, order)], cmap="RdBu_r", vmin=-0.7, vmax=0.7)
bounds = np.flatnonzero(np.diff(pd.factorize(net[order])[0])) + 0.5
for b in bounds:
    a.axhline(b, color="k", lw=0.5)
    a.axvline(b, color="k", lw=0.5)
ticks = [np.mean(np.where(net[order] == n_)[0]) for n_ in pd.unique(net[order])]
a.set_yticks(ticks, pd.unique(net[order]), fontsize=8)
a.set_xticks([])
a.set_title("Group FC (24P+2P, scrubbed), ordered by Yeo network")
plt.colorbar(im, ax=a, fraction=0.046)
a = ax[0, 2]
bins = np.quantile(dist, np.linspace(0, 1, 11))
mid = (bins[:-1] + bins[1:]) / 2
for st in ("0P", "6P", MAIN, "24P+2P+GSR+scrub"):
    r = partial_r(Zs[st], fdv, grp.astype(float))[0]
    a.plot(mid, [r[(dist >= lo) & (dist <= hi)].mean() for lo, hi in zip(bins[:-1], bins[1:])], "o-", ms=3, label=st)
a.axhline(0, color="gray", lw=0.8)
a.set_xlabel("distance between parcels (mm)")
a.set_ylabel("mean QC-FC (partial r)")
a.set_title("Distance dependence of motion artefact")
a.legend(fontsize=8)
a = ax[1, 0]
a.hist(null_r, bins=80, density=True, alpha=0.5, label="phase-randomized")
a.hist(r_obs, bins=40, density=True, histtype="step", lw=1.5, label="observed")
a.axvline(thr_fwer, color="C3", ls="--", lw=1)
a.axvline(-thr_fwer, color="C3", ls="--", lw=1)
a.set_xlabel("correlation r (one adult)")
a.set_title("Edge-level null: phase randomization")
a.legend(fontsize=8)
a = ax[1, 1]
xb = np.arange(3)
a.bar(xb - 0.18, [C15, E15, Q15], 0.36, label="observed")
a.bar(xb + 0.18, [np.mean(Cr), np.mean(Er), np.mean(Qr)], 0.36, yerr=[np.std(Cr), np.std(Er), np.std(Qr)], label="degree-preserving null")
a.set_xticks(xb, ["C", "E", "Q"])
a.set_title("Group network (density 0.15) vs null")
a.legend(fontsize=8)
a = ax[1, 2]
for k, (lab, sel) in enumerate((("children", grp), ("adults", ~grp))):
    a.scatter(fdv[sel], mets[sel, 2], s=22, label=lab)
a.set_xlabel("mean FD (mm)")
a.set_ylabel("modularity Q (density 0.15)")
a.set_title("Individual modularity vs head motion")
a.legend(fontsize=8)
plt.tight_layout()

# %% [markdown]
# ## 7. 解读与局限
#
# **结果**
#
# 1. 3–4 岁儿童的头动明显大于成人，且个体差异极大；按事先定好的规则剔帧、排除后剩 26 名儿童和 8 名成人。排除的 6 人中 5 人是儿童。
# 2. 去噪方案决定了结论的形状：只回归 6 个头动参数时，约 12% 的连接与平均 FD 显著相关，并呈近强远弱的距离依赖；24 参数 + 白质 + 脑脊液 + 剔帧把 QC-FC 降到接近机会水平（约 5%），距离依赖基本消失。儿童与成人差异显著的边数在不同方案间从 0 到数百条不等，控制平均 FD 后普遍大幅减少。
# 3. 主方案下的组平均网络有明显的模块结构：$C$、$Q$ 远高于度保持随机网络，$E$ 接近随机网络；模块与 Yeo 7 网络部分对应，一致性远超标签置换的零分布。
# 4. 成人的个体模块度高于儿童（不控制头动时 $p\approx0.04$），控制平均 FD 后变为边缘显著（$p\approx0.06$）；成人的网络内连接也明显更强。方向与“发育过程中功能网络分离度增加”的文献一致，但在这份样本里证据很弱。
# 5. 相位随机化显示 BOLD 自相关使相关系数的零分布变宽约三分之一；单被试层面判断“哪条连接存在”时，不能用独立样本公式。
#
# **局限**
#
# - **样本小且极不平衡**：成人只有 8 人，任何组间结论都不稳定；儿童只覆盖 3–4 岁，不能代表“3–12 岁儿童”，更不能外推到整个发育过程。
# - **头动与组别共线**：控制平均 FD 既去掉了混杂，也可能去掉了真实的组间差异；剔帧和排除又让样本偏向安静的孩子。更好的设计是按头动匹配、扩大成人样本，或在更大的数据集中复现。
# - **不只是头动**：3–4 岁儿童的脑体积、头形与成人差别很大，配准到成人模板（MNI152NLin2009cAsym）的误差和部分容积效应在两组间不同，会影响脑区平均信号；本数据没有提供评估配准质量的信息。
# - **观影而非静息**：两组都在看同一段动画，刺激驱动的共同成分会进入功能连接，而且儿童与成人对电影的理解和注意不同；结论不能直接当作静息态连接的发育差异。
# - **教学用数据**：功能像降采样到 4 mm，并以 8 位整数存储，体素水平的量化步长因人而异（6–21 个强度单位）；脑区平均能缓解，但精度不如原始数据。没有带通滤波、没有用 CompCor 或 ICA-AROMA 等其他方案；图谱只用了 100 区的 Schaefer，结论应在其他分区和密度下复核。
# - 网络指标依赖比例阈值和二值化；Louvain 结果有随机性（这里固定种子，取多次中的最优）。所有这些选择都应事先登记，结果作为敏感性分析报告（见[方法部分怎么写](fmri-data-practice.methods-reporting.html)）。
#
