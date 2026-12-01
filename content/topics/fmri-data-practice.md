---
id: fmri-data-practice
title: fMRI 数据与脑网络分析实践
en: "fMRI data in practice: from scanner to connectivity matrix"
domain: brain
legacy: L17
summary: 从 BOLD 信号、实验设计与一般线性模型，到预处理、去噪、数据格式与 nilearn 流程，说明 fMRI 脑网络分析每一步怎么做、怎么检查、怎么报告。
keywords: [fMRI, BOLD, 血流动力学响应函数, 实验设计, 一般线性模型, 预白化, 静息态, 自然观影, 预处理, 头动, 帧位移, scrubbing, 混杂回归, QC-FC, DICOM, NIfTI, BIDS, fMRIPrep, nilearn, 连接矩阵, 平衡准确率, 信息泄漏, 公开数据, 方法报告]
synonyms: [functional MRI, 功能磁共振, blood-oxygen-level-dependent, 血氧水平依赖, 神经血管耦合, HRF, hemodynamic response function, 双伽马, 组块设计, 事件相关设计, GLM, general linear model, 设计矩阵, 预白化, prewhitening, AR(1), 二级分析, 团块推断, 静息态, resting state, 自然观影, naturalistic, movie watching, ISC, ALFF, ReHo, 时间层校正, slice timing, 空间标准化, MNI152NLin2009cAsym, framewise displacement, FD, DVARS, std_dvars, censoring, 24P, 36P, aCompCor, ICA-AROMA, 全局信号回归, GSR, QC-FC, tDOF, dcm2niix, NIfTI-1, affine, sform, BIDS, events.tsv, derivatives, fMRIPrep, MRIQC, DPABI, DPARSF, SPM, FSL, AFNI, CONN, nilearn, NiBabel, NiftiLabelsMasker, ConnectivityMeasure, load_confounds_strategy, signal.clean, Ledoit-Wolf, tangent, Fisher z, FDR, Benjamini-Hochberg, ANCOVA, balanced accuracy, 多数类基线, cross-validation, LeaveOneGroupOut, data leakage, double dipping, OpenNeuro, ds000228, ABIDE, ADHD-200, REST-meta-MDD, COBIDAS]
demos: []
reviewed: 2026-11-30
---

## 概述 {#overview}

[脑连接组：结构与功能连接](brain-connectome.html)讨论的是“脑网络是什么、怎样构建、怎样解读”：节点怎么选、边怎么估计、阈值怎么定、指标怎么比较。本专题往前退一步，讨论**数据本身**：功能磁共振（functional MRI, fMRI）的信号从哪里来，扫描仪输出的文件长什么样，从原始影像到每人一张连接矩阵的每一步具体怎么做，做完怎么检查，最后在论文里怎么写。前者回答“为什么这样分析”，后者回答“怎样把分析做对”。

全专题围绕一条从扫描仪到结论的链条展开：

1. **信号**：[BOLD 信号与神经血管耦合](fmri-data-practice.bold-signal.html)说明 fMRI 测的是什么、不是什么；[血流动力学响应与实验设计](fmri-data-practice.hrf-design.html)和[一般线性模型与组水平推断](fmri-data-practice.glm.html)给出任务态分析的模型；[任务态、静息态与自然观影](fmri-data-practice.task-rest-naturalistic.html)比较三种采集范式对功能连接的含义。
2. **清洗**：[预处理流程](fmri-data-practice.preprocessing-pipeline.html)逐步说明每一步解决的问题；[头动与去噪](fmri-data-practice.motion-denoising.html)讨论功能连接最大的混杂因素以及怎样用 QC-FC 检查去噪效果。
3. **数据与工具**：[数据格式：DICOM、NIfTI 与 BIDS](fmri-data-practice.data-formats.html)和[分析工具生态](fmri-data-practice.tool-ecosystem.html)。
4. **动手**：[从 4D 影像到连接矩阵](fmri-data-practice.nilearn-pipeline.html)用 nilearn 在真实数据上走完整个流程；[组间比较与预测建模的统计陷阱](fmri-data-practice.group-inference-pitfalls.html)讨论头动协变量、多重比较、类别不平衡和信息泄漏。
5. **数据来源与报告**：[公开数据资源与使用规范](fmri-data-practice.open-data.html)、[方法部分怎么写](fmri-data-practice.methods-reporting.html)。

本专题处理影像的代码都在一份真实数据上运行过：nilearn 自带的发育 fMRI 数据集中 40 名被试（儿童 31 人、成人 9 人），他们在扫描时**观看一部动画短片**——这是自然观影态，不是静息态，借用它只是为了演示静息态式的连接分析流程。文中给出的输出都来自这份数据，并在 nilearn 0.13.0 与 0.14.1 上核对过；一级/二级 GLM 和解码的模板代码用模拟影像核对了参数与输出结构。只依赖 numpy/scipy 的示例（HRF 卷积、预白化、FD 与 scrubbing、混杂回归的投影性质、QC-FC、平衡准确率、分组交叉验证、FDR）在本专题的代码示例页中，可在浏览器里直接运行。

连接矩阵得到以后怎样阈值化、计算哪些图论指标、如何做网络层面的统计，见[阈值与加权](brain-connectome.thresholding.html)、[加权脑网络指标与归一化](brain-connectome.weighted-metrics.html)和[组间比较与统计验证](brain-connectome.group-comparison.html)；流程中每个分叉点对结论的影响汇总在[从 fMRI 到结论：分析流程与选择](brain-connectome.pipeline.html)。

## BOLD 信号与神经血管耦合 {#bold-signal}

fMRI 并不直接测量神经元放电。它测的是**血氧水平依赖**（blood-oxygen-level-dependent, BOLD）信号：局部血液中脱氧血红蛋白含量的变化。Ogawa 等（1990, *PNAS*）在大鼠上首先报告了这种对比，Kwong 等（1992, *PNAS*）在人体初级感觉刺激下观察到了相应的动态信号变化，此后 BOLD fMRI 成为无创研究人脑功能的主要手段。

::: {.callout-def}
**BOLD 信号**：用 T2\* 加权的快速成像序列（通常是梯度回波平面成像，EPI）采集、随局部脱氧血红蛋白浓度变化的 MR 信号。脱氧血红蛋白是顺磁性的，会使局部磁场不均匀、加快 T2\* 衰减；它的浓度下降时，信号升高。BOLD 没有物理单位意义上的绝对零点，只能比较同一体素在不同时刻、不同条件下的**相对变化**。
:::

### 从神经活动到 MR 信号：一条因果链

1. **能量需求**：突触传递与局部神经计算增加，局部耗氧略有上升。
2. **神经血管耦合**（neurovascular coupling）：神经元、星形胶质细胞与血管壁细胞共同调节小动脉和毛细血管的口径，使局部脑血流（CBF）增加（综述见 Attwell 等, 2010, *Nature*）。
3. **供大于求**：血流增加远超耗氧增加。Fox & Raichle（1986, *PNAS*）用正电子发射断层成像测得，体感刺激时局部 CBF 平均增加 29%，而局部氧代谢率（CMRO₂）只增加约 5%。
4. **脱氧血红蛋白下降**：多送来的氧没有被用完，静脉端氧合比例上升、脱氧血红蛋白浓度下降；与此同时，血容量（CBV）中度增加，部分抵消这一效应。
5. **信号升高**：脱氧血红蛋白减少，磁场更均匀，T2\* 变长，梯度回波信号升高。

Buxton 等（1998, *Magn Reson Med*）的“气球模型”把血流、静脉血容量与脱氧血红蛋白写成耦合的动力学方程，可以产生初始下降、过冲和刺激后下冲等瞬态；动态因果模型的血流动力学部分正是这类模型（见[有效连接](brain-connectome.effective-connectivity.html)）。

### BOLD 反映的是哪一种神经活动

Logothetis 等（2001, *Nature*）在猴视觉皮层同时记录局部场电位（LFP）、放电和 BOLD：在只有瞬态放电的记录点上，LFP 是唯一与血流动力学响应显著相关的信号，且 LFP 对 BOLD 的预测优于多单元放电。BOLD 因而更多反映一个区域的**输入与局部加工**，而不是它的放电输出——两个区域 BOLD 相关，不等于它们的输出神经元同步放电。Logothetis（2008, *Nature*）系统讨论了由此带来的解读限制。

### 时间与空间尺度

- **空间**：3T 扫描常见体素边长 2–3 mm，一个体素内有大量神经元；信号还会被引流静脉“拖向”下游，空间特异性低于体素尺寸。
- **时间**：每个重复时间（TR）采一幅全脑像，常见 TR 为 0.7–2 s；HCP 静息态数据达到 2 mm 体素、约 0.7 s 的时间分辨率，每人共 1 小时（Smith 等, 2013, *NeuroImage*）。但 BOLD 本身是神经活动的低通“模糊”，短暂刺激后约 5 s 才达峰。
- **数据形态**：一次扫描是一个 4D 数组。本专题的示例数据原始采集矩阵为 64 × 64 × 32 层、168 个时间点，TR = 2 s、TE = 30 ms，3T Siemens 扫描仪（OpenNeuro ds000228 的元数据）；nilearn 提供的版本经 fMRIPrep 预处理并重采样到 4 mm，每人是 50 × 59 × 50 × 168 的数组。

::: {.callout-warn}
**BOLD 不是神经放电的“读数”。** 常见的误读有三类：（1）把 BOLD 幅度直接当作放电率，跨脑区比较绝对大小——不同区域的血管密度、基线血流和 HRF 形状不同；（2）把 BOLD 时间上的先后当作神经事件的先后——区域间 HRF 延迟的差异可达数秒，足以颠倒格兰杰因果的方向（见[有效连接](brain-connectome.effective-connectivity.html)）；（3）忽略 BOLD 的非神经来源——呼吸、心跳、动脉血二氧化碳分压的变化都会改变血流，从而改变 BOLD（例如 Birn 等, 2006, *NeuroImage* 关于呼吸变化的研究）。
:::

::: {.callout-bio}
**神经血管耦合本身可能随疾病和年龄改变。** 衰老、卒中、小血管病、某些药物都可能改变血管反应性，使同样的神经活动产生不同的 BOLD 响应（Attwell 等, 2010；Hillman, 2014, *Annu Rev Neurosci*）。因此，患者组 BOLD 激活或功能连接降低，至少有“神经活动改变”和“血管反应改变”两种解释。研究血管病或老年人群时，可考虑加入脑血流（如动脉自旋标记）或血管反应性测量，并在讨论中说明这一限制。
:::

## 血流动力学响应与实验设计 {#hrf-design}

### 血流动力学响应函数

一个极短的神经事件引起的 BOLD 变化称为**血流动力学响应函数**（hemodynamic response function, HRF）。它缓慢上升，约 5 s 达峰，随后回落到基线以下形成下冲，约 25 s 后才基本回到基线。分析软件通常用两个伽马密度函数之差来近似它（双伽马 HRF）：

$$
h(t)=\frac{t^{a_1-1}e^{-t/b_1}}{\Gamma(a_1)\,b_1^{a_1}}-c\,\frac{t^{a_2-1}e^{-t/b_2}}{\Gamma(a_2)\,b_2^{a_2}},\qquad t\ge 0 .
$$

SPM 的典型 HRF 取 $a_1=6,\ a_2=16,\ b_1=b_2=1\ \text{s},\ c=1/6$（nilearn 的 `spm_hrf` 用同样的参数，比值取 0.167）。数值计算给出：峰值在 5.0 s，下冲最低点在 15.75 s，下冲深度约为峰值的 0.089 倍，约 12.1 s 时由正转负，24.8 s 以后幅度不再超过峰值的 1%。nilearn 的 Glover HRF（`glover_hrf`）峰值同样在 5.0 s，但下冲更早（12.3 s）、更深（约为峰值的 0.26 倍）。注意 nilearn 的 `FirstLevelModel` **默认用 Glover HRF**（`hrf_model="glover"`），与 SPM 默认不同，报告时要写明。

HRF 在脑区之间、个体之间都有差异。常见做法是在设计矩阵中加入 HRF 的时间导数（吸收峰值的小幅偏移）和离散度导数（吸收宽度变化），即 `hrf_model="spm + derivative"` 或 `"spm + derivative + dispersion"`（Friston 等, 1998, *NeuroImage*）；不对形状作假设时可用有限冲激响应（FIR）基，代价是参数多、方差大。

### 线性时不变假设与卷积

把 BOLD 看成神经活动经过一个线性时不变（LTI）系统的输出，预测响应就是刺激序列 $s(t)$ 与 HRF 的卷积：

$$
x(t)=(s*h)(t)=\int_0^{\infty}h(\tau)\,s(t-\tau)\,d\tau .
$$

Boynton 等（1996, *J Neurosci*）在人 V1 上检验了这一假设：长刺激的响应可由短刺激的响应预测。线性意味着相邻事件的响应可以叠加——代码示例中，相隔 4 s 的两个 1 s 事件叠加后的峰值是单个事件的 1.41 倍。但刺激很短或很密时会偏离线性：Lewis 等（2016, *PNAS*）用快速 fMRI 检测到 0.75 Hz 的振荡响应，幅度比典型线性模型的预测大一个数量级。实际计算在比 TR 细得多的网格上卷积（nilearn 的 `oversampling` 默认 50 倍），再在每个采集时刻取样。

### 组块设计与事件相关设计

| 设计 | 做法 | 优点 | 代价 |
|---|---|---|---|
| 组块设计（block） | 任务与休息成段交替，如 30 s / 30 s | 信号变化大，**检测力**（detection power）高，适合功能定位 | 难以分离单个试次；被试容易形成预期、习惯化 |
| 事件相关设计（event-related） | 短刺激，间隔随机（抖动，jitter） | 可估计单个试次与 HRF 形状，**估计效率**（estimation efficiency）高；可按行为反应事后分类 | 检测力较低，需要更多试次 |
| 混合/半随机设计 | 介于两者之间 | 在两种目标之间折中 | 设计需要计算优化 |

Liu 等（2001, *NeuroImage*）证明检测力与估计效率之间存在根本的权衡：随机设计估计效率最高、检测力差；组块设计反之；半随机设计以不到两倍的扫描时长同时接近两者的最佳值。对给定对比 $c$，设计的统计效率可写成

$$
\operatorname{eff}(c)=\frac{1}{c^\top (X^\top X)^{-1}c},
$$

它正比于对比估计的方差的倒数（推导见[数学推导与算法](fmri-data-practice.derivations.html)）。比较候选设计时，可以先生成各自的设计矩阵，计算这个量，再决定刺激序列。

::: {.callout-warn}
**组块周期必须短于高通滤波的截止周期。** 扫描仪漂移是缓慢的，分析时用高通滤波（或余弦漂移回归量）去掉低频成分：nilearn 的 `FirstLevelModel` 默认 `high_pass=0.01` Hz（周期 100 s），SPM 的默认截止周期是 128 s。如果一个“任务 + 休息”周期长达 200 s，任务效应本身的主频就低于截止频率，会和漂移一起被滤掉。设计组块长度时先算一下主频。
:::

### 事件文件

BIDS 规定任务态数据必须配一个 `*_events.tsv`：`onset`（相对于数据文件中第一个时间点开始采集的时刻，单位秒）和 `duration`（秒）是必需列，`trial_type` 等是可选列。如果开头的非稳态帧在保存前就被丢弃，时间零点对应的是**第一个保存下来的时间点**，而不是第一个采集的时间点——这是事件时间错位最常见的来源之一。用 nilearn 生成设计矩阵：

```python
import numpy as np
import pandas as pd
from nilearn.glm.first_level import make_first_level_design_matrix

frame_times = np.arange(168) * 2.0                       # 每个时间点的采集时刻（s）
events = pd.DataFrame({"onset": [20, 80, 140, 200, 260],
                       "duration": [30] * 5,
                       "trial_type": ["task"] * 5})
X = make_first_level_design_matrix(frame_times, events,
                                   hrf_model="spm + derivative",
                                   drift_model="cosine", high_pass=0.01)
print(list(X.columns))
# ['task', 'task_derivative', 'drift_1', ..., 'drift_6', 'constant']
```

## 一般线性模型与组水平推断 {#glm}

任务态 fMRI 分析的核心是**一般线性模型**（general linear model, GLM）。对每个体素，把 $T$ 个时间点的信号写成

$$
y=X\beta+\varepsilon,\qquad y\in\mathbb R^{T},\ X\in\mathbb R^{T\times p}.
$$

设计矩阵 $X$ 的每一列是一个回归量：各实验条件的预测响应（刺激序列卷积 HRF）、HRF 导数、头动参数等混杂变量、低频漂移项和常数项。Friston 等（1994, *Hum Brain Mapp*）把这一框架引入功能成像，形成了“统计参数图”（statistical parametric mapping）的分析范式：对每个体素分别拟合一次，几万到几十万个体素就得到一张全脑统计图。

### 估计与对比

普通最小二乘（OLS）估计为 $\hat\beta=(X^\top X)^{-1}X^\top y$。检验“条件 A 的响应大于条件 B”，用对比向量 $c$（如 $c=[1,-1,0,\dots]^\top$）：

$$
t=\frac{c^\top\hat\beta}{\sqrt{\hat\sigma^2\,c^\top (X^\top X)^{-1}c}},\qquad \hat\sigma^2=\frac{\lVert y-X\hat\beta\rVert^2}{T-p},
$$

在误差独立同分布的正态假设下服从自由度 $T-p$ 的 $t$ 分布。几个实践要点：

- **β 的含义取决于缩放**：nilearn 的 `signal_scaling` 默认把信号换算成相对均值的百分比变化，跨研究比较 β 前要确认缩放方式。
- **共线性抬高方差**：两个条件的回归量高度相关（如刺激紧接反应）时，$c^\top(X^\top X)^{-1}c$ 变大，对比几乎无法估计。
- **混杂回归量放进同一个模型**：头动参数让与头动同步的信号变化由它们“吸收”；但若头动与任务同步（如说话），也会吸收一部分任务效应。

### 时间自相关与预白化

fMRI 噪声在时间上是自相关的（低频漂移、生理节律、缓慢的神经波动），残差并不独立。OLS 估计仍然无偏，但 $\hat\sigma^2 c^\top(X^\top X)^{-1}c$ 不再是 $c^\top\hat\beta$ 方差的正确估计；当任务回归量变化缓慢（如组块设计）而噪声正自相关时，方差被低估，$t$ 值虚高。代码示例中，在 AR(1) 噪声（系数 $\varphi$）上模拟无激活的体素：$\varphi=0.3$ 时 OLS 在名义 5% 水平下的假阳性率为 14.2%，$\varphi=0.5$ 时为 24.2%；用残差估计 $\varphi$ 后**预白化**，假阳性率回到 6%–7%。这两个数字可以用一个近似公式预先算出（见[数学推导与算法](fmri-data-practice.derivations.html)）。

各软件的处理方式不同：SPM 用 ReML 估计全脑共享的 AR(1) 加白噪声模型；FSL 的 FILM 在高通滤波后估计每个体素的自相关并做空间平滑后预白化（Woolrich 等, 2001, *NeuroImage* 比较了各种估计方法，发现这样可把偏差降到接近零）；nilearn 的 `FirstLevelModel` 默认 `noise_model="ar1"`，把体素按 AR 系数分箱后预白化。

### 从个体到组

单个被试的 GLM 称为**一级分析**，得到每人一张对比图。要回答“人群中这个区域是否参与该任务”，需要**二级分析**：把所有被试的对比图作为因变量，做单样本 $t$ 检验、组间比较或带协变量的回归，被试被视为随机效应。

```python
import pandas as pd
from nilearn.glm.first_level import FirstLevelModel
from nilearn.glm.second_level import SecondLevelModel
from nilearn.glm import threshold_stats_img

# 一级：每个被试一个模型（bold_imgs、events_list、confounds_list 为各被试的数据）
con_imgs = []
for bold, events, conf in zip(bold_imgs, events_list, confounds_list):
    flm = FirstLevelModel(t_r=2.0, hrf_model="spm + derivative",
                          drift_model="cosine", high_pass=0.01,
                          noise_model="ar1", smoothing_fwhm=6)
    flm = flm.fit(bold, events=events, confounds=conf)
    con_imgs.append(flm.compute_contrast("task", output_type="effect_size"))

# 二级：单样本 t 检验（截距），FDR 控制
design = pd.DataFrame({"intercept": [1] * len(con_imgs)})
slm = SecondLevelModel().fit(con_imgs, design_matrix=design)
z_map = slm.compute_contrast("intercept", output_type="z_score")
thr_map, z_thr = threshold_stats_img(z_map, alpha=0.05, height_control="fdr",
                                     cluster_threshold=0, two_sided=True)
```

这段代码在 nilearn 0.13.0 与 0.14.1 上用模拟影像（8 名“被试”，一个 27 体素的激活块）运行核对过：FDR 阈值约 $z=3.24$，检出 28 个体素。

### 多重比较

全脑数万次检验，不校正就会有成千上万个假阳性。常用的控制方式：

- **族错误率**（FWE）：Bonferroni（过于保守，因为相邻体素高度相关）、高斯随机场理论、置换检验（Nichols & Holmes, 2002, *Hum Brain Mapp*）；
- **错误发现率**（FDR）：控制被宣布显著的结果中假发现的期望比例（Genovese 等, 2002, *NeuroImage* 把 Benjamini–Hochberg 方法引入神经影像；推导见[数学推导与算法](fmri-data-practice.derivations.html)）；
- **团块水平推断**：先用一个初始阈值（cluster-defining threshold, CDT）得到连通的团块，再按团块大小判断显著性；TFCE（Smith & Nichols, 2009, *NeuroImage*）避免了人为选择初始阈值。

::: {.callout-warn}
**团块推断的初始阈值不能太宽。** Eklund 等（2016, *PNAS*）用真实静息态数据构造约 300 万次“无效应”的随机组分析，发现 SPM、FSL、AFNI 的参数法团块推断的实际族错误率远高于名义的 5%，主要原因是空间自相关函数不符合假定的高斯形状，而非参数的置换检验能给出名义水平。Woo 等（2014, *NeuroImage*）调查了 814 篇 fMRI 论文，发现 $p<0.01$ 这类宽松初始阈值普遍存在，且选择主要由软件默认值决定，建议把 $p<0.001$ 作为初始阈值的下限。团块显著只说明“团块内某处有信号”，不能说团块中每个位置都显著。
:::

::: {.callout-bio}
**任务态 fMRI 的个体信度有限。** Elliott 等（2020, *Psychol Sci*）对 90 个实验（1008 人）做荟萃分析，任务激活的平均组内相关系数（ICC）只有 0.397；HCP 与 Dunedin 研究中 11 种常用任务的先验脑区激活，ICC 在 0.067–0.485 之间。组水平稳定的激活图，不等于能可靠地区分个体——用于个体差异或生物标志物研究时必须先评估信度。
:::

## 任务态、静息态与自然观影 {#task-rest-naturalistic}

同一台扫描仪、同样的序列，采集时被试在做什么，决定了数据能回答什么问题。

| 范式 | 被试在做什么 | 典型问题 | 主要分析 | 对功能连接的含义 |
|---|---|---|---|---|
| 任务态 | 按设计执行任务 | 哪里在做这件事？条件之间有何差异？ | GLM、解码、任务调制的连接（如 PPI） | 连接中混有任务诱发的共同激活，需显式建模 |
| 静息态 | 不做任务，安静躺 5–15 分钟（睁眼或闭眼） | 哪些区域自发地一起波动？ | 种子点相关、ICA、ROI–ROI 连接矩阵、ALFF/ReHo | 被认为反映“内在”功能组织，但受觉醒、困倦和头动影响 |
| 自然观影/聆听 | 看电影、听故事 | 真实刺激下脑如何处理信息？个体差异如何？ | 被试间相关（ISC/ISFC）、连接、编码模型 | 连接 = 刺激驱动成分 + 内在成分，二者需要区分 |

### 静息态

Biswal 等（1995, *Magn Reson Med*）在静息被试的运动皮层中发现，低频（< 0.1 Hz）BOLD 波动在左右运动区之间高度相关，并把这种相关称为功能连接。此后，种子点相关、独立成分分析（ICA）和按图谱计算 ROI–ROI 连接矩阵成为静息态分析的主要方法（综述见 Fox & Raichle, 2007, *Nat Rev Neurosci*）。局部指标中，低频振幅（ALFF）及其分数形式 fALFF（0.01–0.08 Hz 功率占全频段功率之比，Zou 等, 2008, *J Neurosci Methods*）和区域一致性（ReHo，用肯德尔和谐系数度量一个体素与邻域时间序列的相似性，Zang 等, 2004, *NeuroImage*）在国内研究中使用广泛。

静息不等于“无状态”。睁眼与闭眼、是否困倦、扫描时长和扫描时段都会改变连接；头动在静息态中没有任务回归量可以分摊，影响尤其大（见[头动与去噪](fmri-data-practice.motion-denoising.html)）。

### 自然观影

让被试看电影或听故事，是介于严格控制的任务与毫无约束的静息之间的范式（综述见 Sonkusare 等, 2019, *Trends Cogn Sci*；发育研究中的应用见 Vanderwal 等, 2019, *Dev Cogn Neurosci*）。它的几个特点：

- **依从性更好**：Vanderwal 等（2015, *NeuroImage*）比较睁眼静息与观看电影，在成人（22 人）和 3–7 岁儿童（13 人）中，观看电影时的头动都显著更低，成人自报睡着的人数也更少。对于儿童和难以配合的患者，这是很实际的优势。
- **被试间同步**：Hasson 等（2004, *Science*）让 5 名被试自由观看半小时电影，发现不同人的皮层活动在视觉、听觉乃至联合皮层逐体素同步。被试间相关（ISC）用“另一个人的大脑”作为模型，只保留刺激锁时的成分；被试间功能相关（ISFC，Simony 等, 2016, *Nat Commun*）把这一思路推广到脑区之间，用于分离刺激驱动的连接与内在波动和非神经噪声。
- **个体差异更突出**：Finn & Bandettini（2021, *NeuroImage*）发现，与静息态相比，观影时测得的功能连接对认知和情绪类特质的预测更准确，用单个不到 3 分钟的片段即可预测，社交内容丰富的片段效果最好。

::: {.callout-warn}
**本专题示例数据是观影态，不是静息态。** nilearn 的发育 fMRI 数据来自 Richardson 等（2018, *Nat Commun*）：122 名 3–12 岁儿童和 33 名成人在扫描时观看同一部动画短片。在它上面算出的“儿童与成人功能连接差异”，可能部分来自两组对影片内容的不同反应（例如对角色心理状态的加工），而不纯是内在网络组织的差异。用它演示静息态式的连接分析流程没有问题，但不能把结果当作静息态结论引用。
:::

## 预处理流程 {#preprocessing-pipeline}

扫描仪输出的 BOLD 数据不能直接用来算连接。预处理的每一步针对一种特定的干扰；下表按常见顺序列出各步骤（顺序并不唯一，括号内为常用工具或参数）。

| 步骤 | 解决的问题 | 常见做法与检查 |
|---|---|---|
| 1. 格式转换 | DICOM 不便分析 | dcm2niix 转为 NIfTI + JSON；检查层采集时间、相位编码方向是否写入 |
| 2. 非稳态帧 | 开头几帧磁化未达稳态 | 丢弃或标记（fMRIPrep 只标记为 `non_steady_state_outlier_XX` 列，不删除）；事件时间零点随之调整 |
| 3. 时间层校正 | 一个 TR 内各层采集时刻不同 | 插值到同一参考时刻（需要 `SliceTiming`）；TR 很短的多带采集常省略 |
| 4. 头动校正 | 同一体素在不同时刻对应不同脑组织 | 刚体配准，得到 3 平移 + 3 旋转参数；查看头动曲线与 FD |
| 5. 磁敏感畸变校正 | 额眶部、颞叶下部的变形与信号丢失 | 场图或反向相位编码像 |
| 6. 配准 | 功能像与个体结构像对齐 | 边界配准（BBR，Greve & Fischl, 2009, *NeuroImage*）；查看灰白质边界叠加图 |
| 7. 空间标准化 | 不同人脑形状不同 | 非线性配准（如 ANTs 的 SyN，Avants 等, 2008）到模板，如 MNI152NLin2009cAsym（Fonov 等, 2011, *NeuroImage*） |
| 8. 空间平滑 | 提高信噪比，吸收残余解剖差异 | 高斯核 FWHM 4–8 mm；ROI 连接分析常省略或减小 |
| 9. 混杂回归 | 头动、生理噪声、漂移 | 24P/36P、aCompCor、ICA-AROMA、GSR；用 QC-FC 和自由度损失评价 |
| 10. 时间滤波 | 低频漂移与高频噪声 | 静息态常用 0.01–0.08 Hz 带通，任务态只做高通；与回归正交进行 |
| 11. 剔除坏帧 | 突发大头动 | FD/DVARS 阈值（scrubbing）；报告每人保留帧数 |
| 12. 质量控制 | 发现失败的步骤 | 逐人查看报告、MRIQC 图像质量指标；排除标准事先写好 |

### 各步骤的要点

**时间层校正**：一个 TR 内各层的采集时刻相差可达接近一个 TR；Sladky 等（2011, *NeuroImage*）的模拟与实测数据显示，其影响取决于 TR 与实验设计，并建议纳入时间层校正。

**空间平滑**：高斯核的半高全宽（FWHM）与标准差的关系为 $\mathrm{FWHM}=2\sqrt{2\ln 2}\,\sigma\approx 2.355\,\sigma$。平滑会把 ROI 边界附近的信号混到邻近 ROI，使相邻节点之间的相关虚高；做 ROI 连接分析时常不平滑或只轻度平滑。nilearn 中 `image.smooth_img` 与 masker 的 `smoothing_fwhm` 二者只能选一个，同时使用会平滑两次。

**标准化模板要写全名。** “MNI 空间”不是一个确定的模板：MNI152Lin、MNI152NLin6Asym、MNI152NLin2009cAsym（fMRIPrep 默认输出空间）是由不同配准方法、不同被试平均得到的不同模板，彼此并不完全重合。图谱必须与数据处在同一模板空间，nilearn 的 masker 会自动把图谱重采样到数据网格，但不会检查二者是否属于同一个模板。

### fMRIPrep 做什么、不做什么

fMRIPrep（Esteban 等, 2019, *Nature Methods*；论文精读见 [Esteban 2019](paper-esteban2019_fmriprep.html)）以 BIDS 数据集为输入，组合 ANTs、FSL、FreeSurfer、AFNI 中各自成熟的步骤，自动完成上表的第 3–7 步，并输出：

- 预处理后的功能像，如 `sub-01_task-rest_space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz`；
- 混杂变量表 `sub-01_task-rest_desc-confounds_timeseries.tsv`（及同名 `.json`），包括 6 个头动参数及其导数与平方、`framewise_displacement`、`dvars` 与 `std_dvars`、白质/脑脊液/全局信号、`a_comp_cor_XX`/`t_comp_cor_XX`、余弦漂移基、`non_steady_state_outlier_XX` 和 `motion_outlier_XX` 指示列；
- 每个被试一份 HTML 可视化报告，以及记录所用软件版本与参考文献的方法描述文本（在输出的 `logs/` 目录中）。

它**不做**去噪回归、时间滤波和平滑，这些留给分析者按研究问题选择（通常在 nilearn 中完成）。几个容易出错的细节：

- **输出目录结构随版本变化**：fMRIPrep 21.0 起默认采用 BIDS 派生数据布局，结果直接写入用户指定的输出目录；更早的版本会在其中再建一个 `fmriprep/` 子目录。写脚本时按所用版本确认路径，推荐把输出目录设为 `<bids>/derivatives/fmriprep`。
- **混杂变量表的文件名也变过**：较早版本叫 `*_desc-confounds_regressors.tsv`，nilearn 的发育数据集就是这种旧格式；20.2 及以后为 `*_desc-confounds_timeseries.tsv`。旧格式缺少导数与平方列，nilearn 的 `load_confounds_strategy` 无法直接读取（见[从 4D 影像到连接矩阵](fmri-data-practice.nilearn-pipeline.html)中的替代写法）。
- **非稳态帧只被标记**：分析时要通过 `sample_mask` 去掉，事件时间也要相应处理。

```bash
# 用 Docker 运行 fMRIPrep（参数示意；需要免费注册获得的 FreeSurfer 许可文件）
fmriprep-docker /data/bids /data/bids/derivatives/fmriprep participant \
    --participant-label 01 \
    --fs-license-file ~/license.txt \
    --output-spaces MNI152NLin2009cAsym
```

预处理之后、建网之前的每个选择对功能连接有何影响（头动、生理噪声、全局信号回归），在[预处理对功能连接的影响](brain-connectome.preprocessing.html)中已有讨论；下一页专门讨论头动与去噪的定量检查。

::: {.callout-warn}
**原始数据只读，所有处理结果放在 `derivatives/` 下。** 这样任何一步出错都可以从头重跑，也便于别人核对。不要在原始 BIDS 目录中覆盖文件，也不要手工修改中间结果而不留记录。
:::

## 头动与去噪 {#motion-denoising}

头动是功能连接研究中最难缠的混杂因素。Power 等（2012, *NeuroImage*）发现，即使做过刚体配准并回归了头动参数，头动仍会在全脑造成系统性的伪相关：许多**长距离相关被削弱、短距离相关被增强**。Van Dijk 等（2012, *NeuroImage*）在 1000 名青年成人中观察到，头动越大，默认网络和额顶控制网络内部的连接越弱，而局部连接和左右运动区之间的连接越强。由于儿童、老人和患者通常动得更多，头动很容易被误读为发育或疾病效应：Satterthwaite 等（2012, *NeuroImage*）在 456 名儿童青少年中发现年龄与头动高度相关，在年龄与头动无关的子样本中，头动对所检查的每一类连接指标都有明显影响。

### 两个逐帧质量指标

::: {.callout-def}
**帧位移**（framewise displacement, FD；Power 等, 2012）：相邻两帧之间 6 个刚体参数变化量的绝对值之和，

$$
\mathrm{FD}_t=|\Delta d_{x,t}|+|\Delta d_{y,t}|+|\Delta d_{z,t}|+r\,(|\Delta\alpha_t|+|\Delta\beta_t|+|\Delta\gamma_t|),\qquad r=50\ \text{mm},
$$

其中转角以弧度计，乘以 $r$ 换算成半径 50 mm 球面上的弧长——50 mm 大约是大脑皮层到头部中心的平均距离。0.01 rad（约 0.57°）的转动相当于 0.5 mm 的位移。

**DVARS**：相邻两帧之间全脑体素强度差的均方根，$\mathrm{DVARS}_t=\sqrt{\langle (I_{v,t}-I_{v,t-1})^2\rangle_v}$（D 指时间导数，VARS 指体素上的均方根）。它的绝对值依赖数据的整体强度与噪声水平；**标准化 DVARS**（fMRIPrep 的 `std_dvars` 列）除以无伪迹时的期望值，使正常帧约为 1（Afyouni & Nichols, 2018, *NeuroImage* 讨论了 DVARS 的分解与推断）。
:::

在示例数据的 40 名被试上，按上式由 `trans_*`、`rot_*` 列逐帧复算 FD，与 fMRIPrep 给出的 `framewise_displacement` 列完全一致（最大差异约 $5\times 10^{-15}$ mm）。注意 FD 有不同的定义：FSL 的 MCFLIRT 输出的相对均方根位移（Jenkinson 等, 2002, *NeuroImage*）是另一种量，数值与 Power 的 FD 不能互换，阈值也不能照搬。

### 去噪策略

| 策略 | 回归量 | 优点 | 局限 |
|---|---|---|---|
| 6P / 12P | 6 个头动参数（及导数） | 简单 | 远远不够（Power 等, 2012；Parkes 等, 2018） |
| 24P | 6 参数 + 导数 + 平方 + 导数平方（Friston 等, 1996, *Magn Reson Med*） | 吸收部分非线性头动效应 | 仍有残余伪迹 |
| 36P | 24P 的思路用于 9 个信号：6 头动 + 白质 + 脑脊液 + 全局信号（Satterthwaite 等, 2013, *NeuroImage*） | 残余 QC-FC 低 | 含全局信号回归；消耗 36 个自由度 |
| aCompCor | 白质/脑脊液掩膜内信号的主成分（Behzadi 等, 2007, *NeuroImage*） | 不需要生理记录 | 高头动数据中效果有限（Parkes 等, 2018） |
| ICA-AROMA | 用 4 个时空特征自动识别头动相关的独立成分（Pruim 等, 2015, *NeuroImage*） | 保留时间自相关结构，自由度损失小 | fMRIPrep 24.0 起不再内置，需另行运行 |
| 剔除坏帧（scrubbing / censoring） | 去掉 FD、DVARS 超阈值的帧 | 对突发大头动最有效 | 每人保留的帧数不同；破坏时间连续性 |
| 全局信号回归（GSR） | 全脑平均信号 | 进一步降低头动、呼吸伪迹 | 改变相关分布，引入负相关；是否使用至今无共识（Murphy & Fox, 2017, *NeuroImage*） |

两项系统比较给出了相互印证的结论。Ciric 等（2017, *NeuroImage*）在 393 名被试中比较了 14 种策略，评价标准包括残余 QC-FC、QC-FC 的距离依赖、网络可识别性和自由度损失：含 GSR 的策略使头动与连接的关联最小，却暴露出距离依赖的伪迹；剔除坏帧能减轻距离依赖，但损失更多数据。Parkes 等（2018, *NeuroImage*）在四个数据集上比较了 19 条流程，结论包括：只回归头动参数和白质/脑脊液信号（无论是否扩展）都不足以去除头动伪迹；aCompCor 可能只适用于低头动数据；剔除坏帧效果好，但**其主要好处来自排除了高头动个体**；GSR 改善了几乎所有流程，但加重了距离依赖；精神分裂症与对照的组间差异高度依赖于预处理策略。

nilearn 的 `load_confounds_strategy` 把这些策略封装成预设（以 nilearn 0.13–0.14 的源代码为准）：

| 预设 | 头动 | 白质/脑脊液 | 其他 |
|---|---|---|---|
| `"simple"` | 24 个（`motion="full"`） | 2 个（均值） | 高通余弦基；可加 `global_signal` |
| `"scrubbing"` | 24 个 | 8 个（均值、导数、平方、导数平方） | 剔除 FD > 0.5 mm 或标准化 DVARS > 1.5 的帧，再剔除剩余片段中短于 5 帧的部分（`scrub=5`） |
| `"compcor"` | 24 个 | — | 解剖 CompCor，默认取全部成分（`n_compcor="all"`） |
| `"ica_aroma"` | — | 2 个 | 需要 fMRIPrep 的 ICA-AROMA 输出 |

nilearn 0.13 把 scrubbing 的默认阈值从 FD 0.2 mm、标准化 DVARS 3 改为 0.5 mm 和 1.5；它的文档提醒，若某被试超过一半的帧被标为高头动，该策略可能不适合，应调整阈值或排除该被试。Power 等（2012）原文的做法略有不同：FD > 0.5 mm 或 DVARS > 0.5%ΔBOLD 的帧被标记，再把每个标记帧的**前 1 帧和后 2 帧**一并标记，并要求剔除后至少保留 125 帧（约 5 分钟）。报告时要写清用的是哪一种规则。

### 示例数据：头动有多大，scrubbing 会删掉多少

在 40 名被试的示例数据上（完整混杂变量表，`reduce_confounds=False`）：

- 平均 FD：儿童 0.36 mm，成人 0.21 mm（方差齐性两样本 $t$ 检验 $p=0.15$，Welch $t$ 检验 $p=0.04$，Mann–Whitney 检验 $p=0.06$）；个人平均 FD 从 0.08 mm 到 1.27 mm 不等，5 人超过 0.5 mm。
- 标准化 DVARS 每人的中位数在 0.97–1.43 之间（总体中位数 1.20），因此“> 1.5”这一条单独就平均标记约 1/5 的帧（每人中位数 32.5 帧）；FD > 0.5 mm 单独标记的帧数中位数为 15.5。
- 按 nilearn 的 scrubbing 规则，每人被剔除的帧数中位数为 49.5（共 168 帧，约 29%），儿童中位数 57、成人 25；最多的一人只剩 18 帧，5 人（其中儿童 4 人）保留不足一半。
- Wang 等（2024, *PLoS Comput Biol*）在同一个数据集（ds000228）上评估 fMRIPrep + nilearn 去噪策略时，排除了平均 FD > 0.25 mm 或在 0.2 mm 阈值下超过 80% 的帧被剔除的被试，并报告排除后儿童组的头动仍高于成人组。按这一标准，这 40 人中有 22 人会被排除——31 名儿童中 19 人，9 名成人中 3 人。

最后一点说明了一个常被忽视的问题：**排除标准本身就与组别相关**。在发育或临床研究中，按头动排除被试会改变两组的构成（留下来的儿童是“特别能保持不动”的儿童），这本身就可能引入偏倚。排除标准应在看结果之前确定，并报告每组排除的人数和排除前后的人口学特征。

### 怎样检查去噪效果：QC-FC 与距离依赖

::: {.callout-def}
**QC-FC**：对每条边，计算被试之间“连接强度（Fisher $z$）”与“平均 FD”的相关，通常用控制年龄、性别等变量的偏相关（Ciric 等, 2017）。理想的去噪结果中，QC-FC 的分布应接近零假设下的分布；还可以看 QC-FC 与两脑区之间欧氏距离的相关（**距离依赖**），头动伪迹通常使近距离边的 QC-FC 更正。
:::

在零假设下，$n$ 名被试、控制一个协变量时，偏相关的 $|r|$ 中位数约为 $0.6745/\sqrt{n-2}$：40 人时约 0.11，35 人时约 0.12。下面的代码接着[从 4D 影像到连接矩阵](fmri-data-practice.nilearn-pipeline.html)的变量运行，对**同一批原始脑区信号**套用 5 种去噪方案，比较 QC-FC（控制年龄）及其距离依赖、平均连接、负连接比例，以及以组别为自变量、平均 FD 为协变量的逐边 GLM 中经 FDR 校正后显著的边数。先用不做任何清洗的 masker 取一次脑区平均，再用 `signal.clean` 尝试各种方案：去趋势、滤波和回归都是对时间序列的线性运算，与空间平均可以交换次序，结果与每次重跑 masker 一致（示例数据上最大差异约 $7\times10^{-14}$），但快得多，便于做[多元宇宙分析](reproducible-research.multiverse-analysis.html)。

```python
from scipy import stats
from nilearn import signal
from nilearn.connectome import sym_matrix_to_vec

def qc_fc(mats, fd, covar):
    """每条边：跨被试的 Fisher z 连接值与平均 FD 的偏相关（控制截距与协变量）。"""
    Z = np.arctanh(sym_matrix_to_vec(mats, discard_diagonal=True))
    C = np.column_stack([np.ones(len(fd)), covar])
    resid = lambda Y: Y - C @ np.linalg.lstsq(C, Y, rcond=None)[0]
    rz, rf = resid(Z), resid(fd[:, None])
    return (rz * rf).sum(0) / np.sqrt((rz ** 2).sum(0) * (rf ** 2).sum(0))

def regressors(tsv, gsr=False):
    """24 头动 + 8 白质/脑脊液（gsr=True 时再加 4 个全局信号项，即 36P）。"""
    df = pd.read_csv(tsv, sep="\t")
    cols = ["trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z",
            "white_matter", "csf"] + (["global_signal"] if gsr else [])
    base = df[cols]
    d = base.diff().bfill()
    return pd.concat([base, d, base ** 2, d ** 2], axis=1).to_numpy()

fd = np.array([pd.read_csv(c, sep="\t")["framewise_displacement"].mean()
               for c in conf_files])                         # 每人平均 FD（mm）
age = pheno["Age"].to_numpy(float)
g = (pheno["Child_Adult"] == "child").to_numpy(float)
dist = sym_matrix_to_vec(np.linalg.norm(coords[:, None] - coords[None], axis=-1),
                         discard_diagonal=True)              # 脑区间欧氏距离（mm）
ok = np.array(n_kept) >= 84                                  # scrubbing 后保留不足一半者剔除
raw = [NiftiLabelsMasker(labels_img=atlas.maps, standardize=None).fit_transform(f)
       for f in func_files]                                  # 只取脑区平均，不做清洗
pipelines = {
    "仅去趋势和滤波": lambda i: (None, None),
    "精简 15 列":     lambda i: (pd.read_csv(conf_files[i], sep="\t").to_numpy(), None),
    "32P":            lambda i: (regressors(full_files[i]), None),
    "32P+scrubbing":  lambda i: scrubbing_confounds(full_files[i]),
    "36P(含GSR)":     lambda i: (regressors(full_files[i], gsr=True), None),
}
for name, make in pipelines.items():
    ts = []
    for i, x in enumerate(raw):
        C, keep = make(i)
        ts.append(signal.clean(x, confounds=C, sample_mask=keep, detrend=True,
                               standardize="zscore_sample", low_pass=0.08,
                               high_pass=0.01, t_r=data.t_r))
    m = conn.fit_transform(ts)
    out = []
    for sel in (np.ones(len(raw), bool), ok):                # 40 人；剔除 5 人后 35 人
        r = qc_fc(m[sel], fd[sel], age[sel])
        Zs = np.arctanh(sym_matrix_to_vec(m[sel], discard_diagonal=True))
        D = np.column_stack([np.ones(sel.sum()), g[sel], fd[sel]])
        b, rss, *_ = np.linalg.lstsq(D, Zs, rcond=None)
        dof = sel.sum() - 3
        t = b[1] / np.sqrt(rss / dof * np.linalg.inv(D.T @ D)[1, 1])
        q = stats.false_discovery_control(2 * stats.t.sf(np.abs(t), dof))
        out.append(f"|QC-FC|={np.median(np.abs(r)):.3f} 距离={stats.spearmanr(r, dist)[0]:+.2f} 显著边={(q < 0.05).sum()}")
    Z = np.arctanh(sym_matrix_to_vec(m, discard_diagonal=True))
    print(f"{name:14s} 平均r={np.tanh(Z).mean():.2f} 负边={np.mean(Z < 0):.0%} | 40人 {out[0]} | 35人 {out[1]}")
```

nilearn 0.14.1 的输出整理如下（“显著边”为 4950 条边中 FDR $q<0.05$ 的条数）：

| 去噪方案 | 平均 $r$ | 负连接比例 | 40 人：$\lvert$QC-FC$\rvert$ 中位数 | 40 人：距离依赖 | 40 人：显著边 | 35 人：$\lvert$QC-FC$\rvert$ 中位数 | 35 人：距离依赖 | 35 人：显著边 |
|---|---|---|---|---|---|---|---|---|
| 仅去趋势和带通滤波 | 0.39 | 9% | 0.176 | −0.18 | 0 | 0.224 | −0.07 | 0 |
| 精简 15 列（数据集自带） | 0.14 | 30% | 0.142 | −0.09 | 3 | 0.155 | −0.05 | 10 |
| 32P | 0.20 | 25% | 0.145 | −0.20 | 0 | 0.142 | −0.05 | 0 |
| 32P + scrubbing | 0.19 | 29% | 0.283 | +0.01 | 0 | 0.123 | +0.16 | 0 |
| 36P（含 GSR） | 0.01 | 50% | 0.134 | −0.17 | 0 | 0.141 | +0.01 | 9 |

几点读法：

1. **不去噪时**，平均相关高达 0.39，QC-FC 中位数明显高于零假设下的约 0.11，且 QC-FC 与距离负相关——近距离的边受头动影响更大，与 Power 等（2012）的描述一致。
2. **scrubbing 而不排除被试，反而最差**（40 人时 $\lvert$QC-FC$\rvert$ 中位数 0.283）。原因是少数被试只剩十几到几十帧，相关系数估计噪声极大，而这些人恰恰是高头动者。排除保留帧不足一半的 5 人后，它变成五种方案中最好的（0.123，接近零假设下的约 0.12）。这正是 Parkes 等（2018）所说“剔除坏帧的好处主要来自排除高头动个体”。这一行 40 人的数值在 nilearn 0.13.0 上略有不同（$\lvert$QC-FC$\rvert$ 中位数 0.253、平均 $r$ 0.18）——差别来自剩余帧数少于回归量个数的被试，此时回归已经退化，结果对数值细节很敏感；表中其余数值两个版本完全一致。
3. **GSR 把平均相关推到 0 附近，负连接占一半**（Murphy & Fox, 2017 讨论的“反相关”问题）。
4. **显著边的数目随去噪方案和被试集合剧烈变化**（0 到 10 条）。在这样小的样本中，没有任何一个“显著边”的结论是稳健的。

::: {.callout-warn}
**自由度可能被耗尽。** 168 帧、TR = 2 s 的扫描，经 0.01–0.08 Hz 带通后，大约只剩 $2\times 168\times 2\ \text{s}\times(0.08-0.01)\ \text{Hz}\approx 47$ 个独立的频率成分（精确计数为 46，推导见[数学推导与算法](fmri-data-practice.derivations.html)）。32P 再消耗 32 个，剩下十几个；若 scrubbing 后只剩 118 帧，带通后约 33 个，回归后几乎为零。Ciric 等（2017）把“自由度损失”作为评价去噪策略的独立标准，原因就在这里：短扫描配上大量回归量，残差里剩下的可能更多是估计噪声而不是信号。对短扫描，要么减少回归量（如用 ICA-AROMA 或较少的 CompCor 成分），要么放宽带通的低通端，要么延长扫描。
:::

### 滤波、回归与剔除坏帧的顺序

去噪各步都是线性运算，但**不能随意交换次序**。先带通滤波、再用未滤波的混杂变量回归，会把混杂变量的高频成分重新带回已滤掉的频段；Hallquist 等（2013, *NeuroImage*）发现这种做法使功能连接被系统性高估，幅度通常为 $r=0.10$–$0.35$，且与头动和心脏伪迹有关。Lindquist 等（2019, *Hum Brain Mapp*）指出每个回归步骤都是一次投影，依次做多个投影会把数据移回已去掉的子空间；补救办法是把所有步骤合成一个线性滤波，或对回归量也做同样的处理。nilearn 的 `signal.clean` 对数据与混杂变量做同样的去趋势和滤波后再回归；scrubbing 配合 Butterworth 滤波时，先用三次样条插补坏帧、滤波，再把数据和混杂变量中的坏帧一起删去。原理见[数学推导与算法](fmri-data-practice.derivations.html)的 E 节，代码示例页用模拟信号展示了三种顺序的差别。

## 数据格式：DICOM、NIfTI 与 BIDS {#data-formats}

拿到脑影像数据的第一天，最常见的问题是“这一堆文件是什么”。四种格式各有分工：

| 格式 | 文件 | 性质 | 现状 |
|---|---|---|---|
| DICOM | `.dcm`（常无后缀） | 医学影像的通信与存储标准，扫描仪原始输出，含患者信息与采集参数 | 医院与扫描仪的标准 |
| Analyze 7.5 | `.hdr` + `.img` | 早期研究格式，头与数据分开 | 已被 NIfTI 取代 |
| NIfTI | `.nii` / `.nii.gz` | 研究用的单文件格式，带空间坐标变换 | 当前主流 |
| BIDS | 目录 + `.nii.gz` / `.json` / `.tsv` | 不是文件格式，是数据集的组织与命名规范 | 国际通用 |

一个比喻：DICOM 是“原片”，NIfTI 是“冲印好的照片”，BIDS 是“相册的整理规则”。

### DICOM 与格式转换

DICOM 文件通常每个切片或每个时间点一个，一次扫描就有成千上万个文件；头部以“标签”记录患者姓名、编号、出生日期等身份信息，以及层厚、TR、回波时间、层采集时间等参数。不同厂商对 DICOM 的实现不同，转换时最容易出错的是功能像的层采集顺序、畸变校正所需的相位编码方向、弥散梯度方向等（Li 等, 2016, *J Neurosci Methods*）。研究中统一用 dcm2niix 转为 NIfTI：

```bash
mkdir -p nifti                                   # 先建好输出目录
dcm2niix -z y -f %p_%s -o ./nifti ./dicom/sub01
# -z y      输出 gzip 压缩的 .nii.gz
# -f %p_%s  文件名 = 序列名（protocol name）_序列号
# -o        输出目录
# 每个序列得到一个 .nii.gz 和一个记录采集参数的同名 .json
```

dcm2niix 能生成 BIDS 风格的 JSON 边车文件，其匿名化选项 `-ba` 默认为 `y`（去掉日期与患者身份信息）。要把整批数据自动整理成 BIDS 目录，可用 HeuDiConv、BIDScoin 或 dcm2bids。

::: {.callout-warn}
**共享前去标识化，结构像还要“去脸”。** 去掉 DICOM 头中的身份信息只是第一步：高分辨率结构像可以三维重建出面部。Schwarz 等（2019, *N Engl J Med*）证明，用通用的人脸识别软件就能把 MRI 重建的面部与研究参与者的照片匹配起来。共享结构像前应做去脸处理，并遵守伦理批件与数据使用协议。
:::

### NIfTI：头文件、数据与 affine

NIfTI-1 文件由 **348 字节的头**和数据两部分组成；单文件 `.nii` 中，头之后还有 4 个字节的扩展标志，因此数据从第 352 字节开始（NIfTI-2 的头为 540 字节，用于超大维度）。头里最重要的字段：

- `dim`：维度与各维大小，4D 功能像为 $(X,Y,Z,T)$；
- `pixdim`：各维的体素大小，第 4 个应为 TR；`xyzt_units` 给出空间与时间单位；
- `datatype`、`scl_slope`、`scl_inter`：存储类型与数值缩放；
- `qform` 与 `sform`：两套“体素下标 → 物理坐标”的变换，各带一个代码（`qform_code`、`sform_code`）说明坐标属于扫描仪空间、配准后的解剖空间还是某个模板空间。

**affine** 是一个 $4\times 4$ 矩阵 $A$，把体素下标 $(i,j,k)$ 映射为毫米坐标：

$$
\begin{pmatrix}x\\y\\z\\1\end{pmatrix}=A\begin{pmatrix}i\\j\\k\\1\end{pmatrix},\qquad
A=\begin{pmatrix}R & t\\ 0 & 1\end{pmatrix},
$$

左上 $3\times3$ 的 $R$ 包含体素大小与方向（旋转、翻转），最后一列 $t$ 是平移。左右方向、图像之间的配准都依赖它；Analyze 格式没有可靠的方向信息，容易左右颠倒，这是 NIfTI 取代它的主要原因之一。图谱本身也是 NIfTI：每个体素存的是它所属脑区的整数标签。

用 NiBabel 检查一个文件（示例数据第一名被试，nilearn 0.13.0 / 0.14.1 环境中的 NiBabel 5.x）：

```python
import nibabel as nib

img = nib.load(func_files[0])
hdr = img.header
print(img.shape)                       # (X, Y, Z, T)
print(hdr.get_zooms())                 # 前 3 个是体素大小（mm），第 4 个是头文件里的“TR”
print(int(hdr["sizeof_hdr"]), hdr.get_xyzt_units())
print(nib.aff2axcodes(img.affine))     # 体素轴的朝向
print(img.affine)                      # 体素下标 (i, j, k) -> MNI 毫米坐标 (x, y, z)
```

输出：

```text
(50, 59, 50, 168)
(4.0, 4.0, 4.0, 1.0)
348 ('unknown', 'unknown')
('R', 'A', 'S')
[[   4.    0.    0.  -96.]
 [   0.    4.    0. -132.]
 [   0.    0.    4.  -78.]
 [   0.    0.    0.    1.]]
```

读法：体素边长 4 mm；体素 $(0,0,0)$ 位于 MNI 坐标 $(-96,-132,-78)$ mm；三个体素轴分别指向右、前、上（RAS）。最值得注意的是第二行：**头文件里的“TR”是 1.0，单位未知**，而这份数据真实的 TR 是 2 s（OpenNeuro 上原始数据的 JSON 写着 `"RepetitionTime": 2`，nilearn 返回的 `data.t_r` 也是 2）。重采样、格式转换都可能把 `pixdim[4]` 弄丢。所以凡是用到 TR 的地方——带通滤波、HRF 卷积、设计矩阵——都要显式传入 `t_r`，并以 BIDS 的 JSON 元数据或数据说明为准，而不是相信 NIfTI 头。

### BIDS：让数据自己说明自己

BIDS（Brain Imaging Data Structure；Gorgolewski 等, 2016, *Scientific Data*；论文精读见 [Gorgolewski 2016](paper-gorgolewski2016_bids.html)）规定文件夹怎样组织、文件怎样命名、元数据放在哪里，使任何人、任何软件拿到数据都能自动识别“谁、哪一次、什么扫描”。

```text
project/
├── dataset_description.json      # 数据集名称、BIDS 版本（必需）
├── participants.tsv              # 每行一名被试：年龄、性别、分组……
├── task-rest_bold.json           # 放在顶层的元数据，对所有被试生效（继承原则）
├── sub-01/
│   ├── anat/sub-01_T1w.nii.gz (+ .json)
│   ├── func/sub-01_task-rest_bold.nii.gz (+ .json)
│   ├── fmap/ …                   # 场图，供畸变校正
│   └── dwi/sub-01_dwi.nii.gz (+ .json .bval .bvec)
└── derivatives/
    └── fmriprep/ …               # 预处理结果，与原始数据分开
```

一个功能像文件名的结构是

```text
sub-01_ses-1_task-rest_run-1_bold.nii.gz
└实体┘ └实体┘ └─实体──┘ └实体┘ └后缀┘└扩展名┘
```

- **实体**（entity）是“键-值”对：`sub`（被试）、`ses`（扫描时段，可选）、`task`（任务名，功能像必需）、`acq`、`dir`、`run`、`echo` 等，按规范规定的顺序排列；
- **后缀**（suffix）`bold` 表示 BOLD 功能像；
- **数据类型**（datatype）`func` 不写在文件名里，而是由文件所在的目录表示——不要把 `bold` 和 `func` 混为一谈。

BIDS 规范要求功能像的 JSON 中必须有 `TaskName`，并且必须给出 `RepetitionTime` 或 `VolumeTiming` 之一；`SliceTiming` 一般为推荐字段，在某些采集方式下为必需。任务态数据必须配 `events.tsv`。顶层的 `task-rest_bold.json` 体现了**继承原则**：靠近根目录的元数据对下层同名数据生效，下层文件可以覆盖。整理好后用 BIDS Validator（网页版或命令行版）检查。采用同一规范后，fMRIPrep、MRIQC 等“BIDS 应用”可以不加修改地处理任何合规数据集，OpenNeuro 上传时也会自动做 BIDS 验证（Markiewicz 等, 2021, *eLife*）。

预处理软件的输出遵循 BIDS-Derivatives 约定，用 `space-`（模板空间）、`desc-`（描述）等实体区分不同产物，例如 `sub-01_task-rest_space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz`。示例数据的文件名 `sub-pixar001_task-pixar_space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz` 就是这样构成的：被试 `pixar001`、任务 `pixar`、MNI152NLin2009cAsym 空间、预处理后的 BOLD。

## 分析工具生态 {#tool-ecosystem}

fMRI 分析没有唯一正确的软件。下表列出常用工具及其定位：

| 工具 | 平台 | 主要用途 |
|---|---|---|
| SPM | MATLAB | 预处理、GLM、统计推断、DCM；经典的“统计参数图”体系 |
| FSL（Jenkinson 等, 2012, *NeuroImage*） | Linux / macOS | FEAT（GLM）、MELODIC（ICA）、FSLeyes（查看） |
| AFNI（Cox, 1996, *Comput Biomed Res*） | Linux / macOS | 预处理与统计，组件可灵活组合 |
| FreeSurfer、ANTs | Linux / macOS | 皮层重建、配准与标准化，常作为其他流程的组件 |
| fMRIPrep、MRIQC（Esteban 等, 2017, *PLoS ONE*） | 容器 | 可复现的预处理；自动图像质量指标与报告 |
| DPABI / DPARSF（Yan & Zang, 2010；Yan 等, 2016, *Neuroinformatics*） | MATLAB + SPM | 图形界面的静息态流程，ALFF、ReHo、功能连接、度中心性等指标与统计；国内用户多，注意与 MATLAB 版本的兼容性 |
| CONN（Whitfield-Gabrieli & Nieto-Castanon, 2012, *Brain Connect*） | MATLAB | 功能连接的图形化工具箱，内置去噪与二级统计 |
| [GRETNA](r-gretna.html)、[BrainNet Viewer](r-brainnet-viewer.html) | MATLAB | 图论分析、脑网络绘图 |
| [nilearn](r-nilearn.html)（Abraham 等, 2014, *Front Neuroinform*）、NiBabel、PyBIDS | Python | 信号提取、连接组、GLM、解码、绘图；读写影像、按 BIDS 查询文件 |
| dcm2niix、HeuDiConv、BIDS Validator、DataLad（Halchenko 等, 2021） | 命令行 | 格式转换、整理成 BIDS、合规检查、数据版本管理与下载 |

### 怎样选择

- **按任务分工，而不是追求“一个软件做到底”**：常见组合是 fMRIPrep 做预处理、nilearn 做信号提取与连接、[NetworkX](r-networkx.html) 或 [bctpy](r-bctpy.html) 做图论分析、统计在 Python 或 R 中完成；习惯图形界面的用户可以用 DPABI/DPARSF 完成预处理和指标计算，再导出连接矩阵。两条路线做的是同一件事，代码路线更便于批量处理、版本管理和复现。
- **软件本身就是一个分析选择。** Bowring 等（2019, *Hum Brain Mapp*）按原文描述，用 AFNI、FSL、SPM 分别重新分析了三项已发表的任务态研究，未阈值化的统计图在定性上相似，但阈值化后的结果之间 Dice 相似系数从 0.000 到 0.684 不等。Botvinik-Nezer 等（2020, *Nature*）让 70 个团队分析同一份数据，也看到了类似的分歧（见[分析流程与选择](brain-connectome.pipeline.html)）。论文中必须写明软件名称和**具体版本号**。
- **混用工具时注意隐含的步骤。** 不同软件对同一步骤的默认参数不同（如 HRF 形状、高通截止、平滑核），把几个工具串起来时，某一步可能被做了两次（如两次平滑、两次高通），或者滤波与回归的顺序不当（见[头动与去噪](fmri-data-practice.motion-denoising.html)）。
- **用容器固定环境。** fMRIPrep、MRIQC 以 Docker/Singularity（Apptainer）镜像发布，镜像标签就是版本号；Python 分析可用虚拟环境加固定版本的依赖文件（见[计算环境与工作流](reproducible-research.computational-environment.html)）。

nilearn 擅长连接组分析、可视化、解码与预测，GLM 和公开数据下载也较完善；它只提供掩膜、平滑、去混杂等轻量预处理，完整的预处理仍应交给 fMRIPrep 等专门流程；扩散成像和脑电/脑磁不在它的范围内，分别可用 DIPY 和 MNE-Python。

## 从 4D 影像到连接矩阵 {#nilearn-pipeline}

nilearn（Abraham 等, 2014）的核心思想是把脑影像变成“样本 × 特征”的矩阵，交给统计和机器学习：一名被试的 ROI 时间序列是“时间点 × 脑区”矩阵，一组被试的连接矩阵展开后是“被试 × 边”矩阵。本页在真实数据上走完从 4D 影像到网络指标的流程。环境：`pip install nilearn networkx scikit-learn matplotlib`；下面的代码在 nilearn 0.13.0 与 0.14.1 上都用同一份数据运行过，输出一致（个别例外已注明）。代码块按顺序在同一个 Python 会话中运行。

::: {.callout-def}
**示例数据**：nilearn 的 `fetch_development_fmri` 提供 Richardson 等（2018）的数据（OpenNeuro ds000228），共 155 人：122 名 3–12 岁儿童、33 名 18–39 岁成人，扫描时**观看同一部动画短片**（观影态，不等同于静息态）。数据已用 fMRIPrep 预处理并重采样到 4 mm，TR = 2 s，每人 168 个时间点（5.6 分钟）。取 `n_subjects=40` 时，nilearn 按全体的比例抽取，得到儿童 31 人、成人 9 人；这 31 名儿童恰好都在 3.5–4.9 岁之间，成人 19–39 岁。每人附带一份“精简”混杂变量表（15 列：6 个头动参数、FD、白质与脑脊液信号、6 个 aCompCor 成分），nilearn 文档说明这一选择只为让示例更真实；`reduce_confounds=False` 则返回 fMRIPrep 的完整表。
:::

### 第 1 步：取数据与图谱

```python
from nilearn import datasets

data = datasets.fetch_development_fmri(n_subjects=40)  # 首次运行联网下载；data_dir= 可指定目录
func_files = data.func        # 每人一个 4D NIfTI：fMRIPrep 预处理后，MNI 空间，4 mm
conf_files = data.confounds   # 每人一个精简混杂变量表（.tsv，15 列）
pheno = data.phenotypic       # pandas 表：Age、Child_Adult、Gender ……
print(len(func_files), "人，TR =", data.t_r, "s")
print(pheno["Child_Adult"].value_counts().to_dict())

atlas = datasets.fetch_atlas_schaefer_2018(n_rois=100, yeo_networks=7, resolution_mm=2)
labels = [x for x in atlas.labels if x != "Background"]
print(len(labels), labels[:2])
```

```text
40 人，TR = 2 s
{'child': 31, 'adult': 9}
100 ['7Networks_LH_Vis_1', '7Networks_LH_Vis_2']
```

Schaefer 2018 图谱（Schaefer 等, 2018, *Cereb Cortex*；资源页 [Schaefer 图谱](r-schaefer-atlas.html)）按静息态功能连接划分皮层，每个脑区名带有所属的 Yeo 7 网络和半球。较新的 nilearn 返回的 `labels` 第一个是 `"Background"`，要先去掉，否则标签与时间序列的列错位。换图谱通常只改这一行，例如解剖图谱 `fetch_atlas_harvard_oxford("cort-maxprob-thr25-2mm")`，或基于连接模式划分的 246 区 [Brainnetome 图谱](r-brainnetome-atlas.html)（[Fan 2016](paper-fan2016_brainnetome.html)）；不同图谱对结果的影响见[常用脑图谱对比与节点尺度](brain-connectome.atlas-comparison.html)。读入一个文件检查头信息的代码与输出见[数据格式](fmri-data-practice.data-formats.html)——其中头文件记录的 TR 是错的，这里一律用 `data.t_r`。

### 第 2 步：提取每个脑区的时间序列

```python
from nilearn.maskers import NiftiLabelsMasker

masker = NiftiLabelsMasker(
    labels_img=atlas.maps,
    standardize="zscore_sample",     # 每条时间序列 z 标准化
    detrend=True,                    # 去线性漂移
    low_pass=0.08, high_pass=0.01,   # 带通滤波（必须同时给 t_r）
    t_r=data.t_r)
ts_list = [masker.fit_transform(f, confounds=c)
           for f, c in zip(func_files, conf_files)]
print(ts_list[0].shape)              # (时间点数, 脑区数)
```

```text
(168, 100)
```

`NiftiLabelsMasker` 做了四件事：把图谱重采样到功能像的网格；在每个脑区内对体素取平均（默认 `strategy="mean"`）；对平均后的信号去趋势、带通滤波并回归混杂变量（滤波与回归按[头动与去噪](fmri-data-practice.motion-denoising.html)所述的正交方式进行）；最后 z 标准化。在本机上 40 人约需 30–50 s。nilearn 0.13 会提示“0.14 起混杂变量将按样本标准差标准化”；只要回归量个数远少于时间点数，这一改动不影响回归结果。

### 第 3 步：按 scrubbing 规则去噪（旧版 fMRIPrep 输出的写法）

对 fMRIPrep 20.2 及以后的输出，一行即可得到 scrubbing 预设的回归量与保留帧：

```python
from nilearn.interfaces.fmriprep import load_confounds_strategy

confounds, sample_mask = load_confounds_strategy(bold_file, denoise_strategy="scrubbing")
ts = masker.fit_transform(bold_file, confounds=confounds, sample_mask=sample_mask)
```

`bold_file` 是 fMRIPrep 输出的 `*_desc-preproc_bold.nii.gz`，函数会在同一目录中找对应的混杂变量表。示例数据来自旧版 fMRIPrep，混杂变量表没有导数和平方列，`load_confounds_strategy` 会报错，所以下面按同样的规则手工构造。用 nilearn 测试数据中的一份 fMRIPrep 21 格式混杂变量表核对过（把其中的 FD 和 DVARS 等比例缩小，使部分帧得以保留）：这个函数给出的保留帧与 `load_confounds_strategy` 完全相同，32 个回归量的数值一致到浮点精度。

```python
import numpy as np
import pandas as pd

def scrubbing_confounds(tsv, fd_thr=0.5, dvars_thr=1.5, min_seg=5):
    """从 fMRIPrep 的完整混杂变量表构造 32 个回归量与 sample_mask，
    规则同 nilearn 的 load_confounds_strategy(denoise_strategy="scrubbing")。"""
    df = pd.read_csv(tsv, sep="\t")
    base = df[["trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z",
               "white_matter", "csf"]]
    deriv = base.diff().bfill()                        # 一阶差分；首行用第二行补
    X = pd.concat([base, deriv, base ** 2, deriv ** 2], axis=1)  # 24 头动 + 8 白质/脑脊液
    bad = ((df["framewise_displacement"] > fd_thr)
           | (df["std_dvars"] > dvars_thr)).to_numpy()
    keep = ~bad
    if bad.any():                                      # 去掉不足 min_seg 帧的残余片段
        edges = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0]))
        for s, e in zip(edges[::2], edges[1::2]):
            if e - s < min_seg:
                keep[s:e] = False
    keep &= ~(df.filter(like="non_steady_state").sum(axis=1) > 0).to_numpy()  # 非稳态帧
    X = X - X[keep].mean()                             # 按保留帧去均值
    return X.to_numpy(), np.flatnonzero(keep)

full_files = datasets.fetch_development_fmri(n_subjects=40, reduce_confounds=False).confounds
ts_scrub, n_kept = [], []
for f, c in zip(func_files, full_files):
    X, keep = scrubbing_confounds(c)
    ts_scrub.append(masker.fit_transform(f, confounds=X, sample_mask=keep))
    n_kept.append(len(keep))
print("保留帧数：中位数", np.median(n_kept), "，最少", min(n_kept),
      "，保留不足一半的被试", sum(n < 84 for n in n_kept), "人")
```

```text
保留帧数：中位数 118.5 ，最少 18 ，保留不足一半的被试 5 人
```

### 第 4 步：计算连接矩阵并画图检查

```python
from nilearn.connectome import ConnectivityMeasure
from nilearn import plotting

conn = ConnectivityMeasure(kind="correlation", standardize="zscore_sample")
mats = conn.fit_transform(ts_list)        # (被试数, 100, 100)
pcorr = ConnectivityMeasure(kind="partial correlation", standardize="zscore_sample")
pmats = pcorr.fit_transform(ts_list)

mean_mat = mats.mean(axis=0)
np.fill_diagonal(mean_mat, 0)
plotting.plot_matrix(mean_mat, labels=labels, vmin=-0.8, vmax=0.8)   # 按图谱顺序排列
coords = plotting.find_parcellation_cut_coords(atlas.maps)            # 各脑区质心（MNI，mm）
plotting.plot_connectome(mean_mat, coords, edge_threshold="98%", node_size=20)
view = plotting.view_connectome(mean_mat, coords, edge_threshold="98%")
view.save_as_html("connectome.html")                                 # 浏览器中三维旋转
```

`ConnectivityMeasure` 的 `kind` 可取 `"covariance"`（**默认值**，所以一定要显式指定）、`"correlation"`、`"partial correlation"`、`"precision"`、`"tangent"`。它默认用 Ledoit–Wolf 收缩估计协方差（Ledoit & Wolf, 2004, *J Multivar Anal*），在脑区数接近时间点数时比样本协方差稳定，因此这里的“相关”严格说是收缩估计下的相关，绝对值略向 0 收缩。显式写出 `standardize="zscore_sample"` 是为了在新旧版本间行为一致。各种连接定义的含义与取舍见[功能连接估计：相关与偏相关](brain-connectome.functional-connectivity.html)。

**画图这一步不能省。** 组平均矩阵按 Schaefer 图谱的顺序排列（先左半球后右半球，半球内按 7 个网络排列），应能看到沿对角线的网络内强连接块，以及左右半球对应脑区之间的“副对角线”。若某一行全为 0、整块颜色异常，往往是图谱没有对齐、某个脑区在视野之外，或混杂变量行数与时间点数不符。

### 第 5 步：检查头动是否仍在影响连接

连接矩阵算出来以后，先不要急着建网，而要检查残余的头动效应：每条边的连接强度与被试平均 FD 在被试间是否相关（QC-FC），这种相关是否随脑区间距离变化。定义、代码以及在这 40 人上比较 5 种去噪方案的结果见[头动与去噪](fmri-data-practice.motion-denoising.html)。

### 第 6 步：阈值化并计算图指标

```python
import networkx as nx

A = np.where(mean_mat > 0, mean_mat, 0)          # 只保留正连接
iu = np.triu_indices_from(A, k=1)
k = int(0.15 * len(iu[0]))                       # 密度 15%
thr = np.sort(A[iu])[-k]
A[A < thr] = 0
G = nx.from_numpy_array(A)                       # 加权无向图，节点 0..99
print(G.number_of_nodes(), G.number_of_edges(), round(nx.density(G), 3))

C = nx.average_clustering(G, weight="weight")
E = nx.global_efficiency(G)                      # 二值
comms = nx.community.louvain_communities(G, weight="weight", seed=1)
Q = nx.community.modularity(G, comms, weight="weight")
bc = nx.betweenness_centrality(G)                # 二值
hubs = [labels[i] for i in sorted(bc, key=bc.get, reverse=True)[:3]]
print(f"C={C:.2f} E={E:.2f} Q={Q:.2f}，{len(comms)} 个模块")
print("介数最高的 3 个脑区：", hubs)
```

```text
100 742 0.15
C=0.28 E=0.50 Q=0.52，5 个模块
介数最高的 3 个脑区： ['7Networks_LH_DorsAttn_Post_1', '7Networks_RH_Cont_pCun_1', '7Networks_LH_SalVentAttn_ParOper_1']
```

100 个脑区共 4950 对，15% 密度保留 742 条边。三点提醒：`global_efficiency` 和这里的 `betweenness_centrality` 按二值图计算，若要用加权最短路径，须先把权重换成距离（如 $1/w$）；Louvain 有随机性，要固定 `seed` 并检查不同种子下的稳定性；指标高低只有与保持度序列的随机网络比较才有意义（见[阈值与加权](brain-connectome.thresholding.html)与[拓扑指标](brain-connectome.topology.html)）。这里在**组平均矩阵**上建图只为演示；做组间比较时应在每个被试的矩阵上分别计算，并在多个密度上检查结论。

### 常见错误检查清单

| 问题 | 症状 | 检查与对策 |
|---|---|---|
| 图谱与数据不在同一模板空间 | 脑区信号很弱或为常数，矩阵出现空行 | 用 `plotting.plot_roi(atlas.maps, bg_img=mean_func)` 叠加检查 |
| 忘了 `t_r` 或用了头文件中错误的 TR | 带通滤波的频率全部错位 | 显式传入 BIDS JSON 中的 `RepetitionTime` |
| 混杂变量行数与时间点不符 | 报错，或回归到错误的时间点 | 剔除非稳态帧和坏帧时，数据与混杂变量必须同步删除（用 `sample_mask`） |
| 标签列表含 `"Background"` | 标签与列错位一位 | 去掉背景标签后核对 `len(labels) == ts.shape[1]` |
| 平滑两次 | 相邻脑区相关虚高 | `smooth_img` 与 `smoothing_fwhm` 二选一 |
| `ConnectivityMeasure` 未指定 `kind` | 得到协方差而非相关 | 显式写 `kind="correlation"` |
| 头动组间不均衡 | “显著差异”随去噪方案大起大落 | 报告各组 FD 分布、QC-FC 和排除人数 |

## 组间比较与预测建模的统计陷阱 {#group-inference-pitfalls}

有了每人一张连接矩阵，最常见的两个问题是：两组的连接有没有差异？能不能用连接组区分个体属于哪一组？两者的陷阱不同。网络水平的统计方法（NBS、置换检验、零模型）见[组间比较与统计验证](brain-connectome.group-comparison.html)和[统计推断与多重比较](network-construction.statistical-inference.html)；本页聚焦在真实数据上最容易出错的几处。

### 逐边比较：把头动放进模型

每人 4950 条边，先做 Fisher $z$ 变换，然后对每条边拟合一个一般线性模型——与[任务态 GLM](fmri-data-practice.glm.html) 的形式完全相同，只是因变量换成了“一条边在 40 个人身上的取值”：

```python
from scipy import stats
from nilearn.connectome import sym_matrix_to_vec

fd = np.array([pd.read_csv(c, sep="\t")["framewise_displacement"].mean()
               for c in conf_files])                       # 每人平均 FD（mm）
Z = np.arctanh(sym_matrix_to_vec(mats, discard_diagonal=True))   # 40 × 4950
g = (pheno["Child_Adult"] == "child").to_numpy(float)

def edgewise_glm(Z, D, col=1):
    """对每条边拟合 Z = D b + e，检验第 col 列系数，返回 t 与双侧 p。"""
    b, rss, *_ = np.linalg.lstsq(D, Z, rcond=None)
    dof = D.shape[0] - D.shape[1]
    se = np.sqrt(rss / dof * np.linalg.inv(D.T @ D)[col, col])
    t = b[col] / se
    return t, 2 * stats.t.sf(np.abs(t), dof)

ones = np.ones_like(g)
for name, D in [("仅组别", np.column_stack([ones, g])),
                ("组别 + 平均 FD", np.column_stack([ones, g, fd]))]:
    t, p = edgewise_glm(Z, D)
    q = stats.false_discovery_control(p)          # Benjamini–Hochberg
    print(f"{name}：FDR q<0.05 的边 {(q < 0.05).sum()} 条")
print(f"平均 FD：儿童 {fd[g == 1].mean():.2f} mm，成人 {fd[g == 0].mean():.2f} mm")
```

```text
仅组别：FDR q<0.05 的边 8 条
组别 + 平均 FD：FDR q<0.05 的边 3 条
平均 FD：儿童 0.36 mm，成人 0.21 mm
```

设计矩阵 $D=[\mathbf 1, g, \mathrm{FD}]$ 中，组别系数检验的是“控制平均头动后的组间差异”，即协方差分析（ANCOVA）。几点要注意：

- **两组 FD 差异“不显著”不等于可以不控制。** 这里两组平均 FD 的差异，方差齐性 $t$ 检验 $p=0.15$、Welch 检验 $p=0.04$，结论本身就随检验方法摇摆；把 FD 放进模型后，显著边从 8 条降到 3 条。显著性检验回答的是“差异是否可与 0 区分”，而混杂的大小取决于 FD 对连接的影响有多大。
- **ANCOVA 不能“校正”掉真实的组间差异。** 当协变量本身与分组有关（儿童天生动得多）时，控制它也会去掉一部分真实的组别效应；Miller & Chapman（2001, *J Abnorm Psychol*）指出，在许多这类情形下，“控制”协变量这一目标本身就无法实现。更稳妥的做法是在设计阶段匹配头动、在被试水平上充分去噪（Ciric 等, 2017 指出，被试水平去噪不足时，仅在组水平把头动作协变量并非万能），并报告不同处理下结论是否一致。
- **多重比较**：4950 次检验用 FDR（推导见[数学推导与算法](fmri-data-practice.derivations.html)）；若关心“成片相连的差异子网络”，NBS（Zalesky 等, 2010, *NeuroImage*）功效更高，但只能在子网络层面下结论。
- **结果对分析选择极其敏感。** 在[头动与去噪](fmri-data-practice.motion-denoising.html)的比较中，同样的 40 人、同样的模型，显著边数随去噪方案在 0 到 3 之间变化；去掉 5 名高头动被试后，在 0 到 10 之间变化。成人只有 9 人，这些结果都只能作为方法演示。

### 分类：准确率会骗人

```python
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC
from sklearn.model_selection import StratifiedKFold, cross_validate

y = pheno["Child_Adult"].to_numpy()
clf = make_pipeline(
    ConnectivityMeasure(kind="tangent", vectorize=True, discard_diagonal=True,
                        standardize="zscore_sample"),
    LinearSVC(class_weight="balanced"))
cv = StratifiedKFold(5, shuffle=True, random_state=0)
res = cross_validate(clf, ts_list, y, cv=cv, scoring=["balanced_accuracy", "accuracy"])
print("多数类基线：", round(max(np.mean(y == "child"), np.mean(y == "adult")), 2))
print(f"平衡准确率 {res['test_balanced_accuracy'].mean():.2f} ± {res['test_balanced_accuracy'].std():.2f}")
print(f"普通准确率 {res['test_accuracy'].mean():.2f}")
```

```text
多数类基线： 0.78
平衡准确率 0.65 ± 0.20
普通准确率 0.82
```

读这三行输出：

1. **多数类基线**：儿童占 31/40 ≈ 0.78，一个什么都不学、永远猜“儿童”的分类器，准确率就是 0.78。普通准确率 0.82 与之相差无几。
2. **平衡准确率**（balanced accuracy）是两类各自召回率的平均，对“永远猜多数类”恒为 0.5（Brodersen 等, 2010）。这里是 0.65，五折之间的标准差高达 0.20（每个测试折只有 1–2 名成人）。`class_weight="balanced"` 让少数类样本的权重更大，但并不能代替正确的评价指标。也可以报告 ROC 曲线下面积（AUC，与阈值无关；Poldrack 等, 2020, *JAMA Psychiatry* 推荐分类问题使用），但每折只有 1–2 名成人时，逐折 AUC 的分辨率极低。
3. **tangent 表示必须放进 Pipeline**：它要先估计全组的“平均”协方差，再把每个人表示为相对它的偏离（Varoquaux & Craddock, 2013, *NeuroImage*；Dadi 等, 2019, *NeuroImage* 在 6 个队列、约 2000 人上的基准比较中，用 tangent 表示连接有利于预测）。放进 Pipeline 后，每一折只用训练折估计参照点，测试折的信息不会进入训练。

同一份数据还能看出三件事（代码在下方）：

```python
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score

# (1) 重复交叉验证：同一数据、不同随机切分，平衡准确率波动多大
rcv = RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=0)
s = cross_val_score(clf, ts_list, y, cv=rcv, scoring="balanced_accuracy").reshape(20, 5).mean(1)
print(f"20 次重复 5 折：平均 {s.mean():.2f}，范围 {s.min():.2f}–{s.max():.2f}")

# (2) 只用平均 FD 一个特征，能否区分儿童与成人？
s_fd = cross_val_score(LogisticRegression(class_weight="balanced"), fd[:, None], y,
                       cv=cv, scoring="balanced_accuracy")
print(f"仅用平均 FD：平衡准确率 {s_fd.mean():.2f}")

# (3) 打乱标签后，在交叉验证之外 / 之内做特征选择
Xz = np.arctanh(sym_matrix_to_vec(mats, discard_diagonal=True))
rng = np.random.default_rng(0)
outside, inside = [], []
for _ in range(50):
    yp = rng.permutation(y)                                    # 标签与数据毫无关系
    Xsel = SelectKBest(f_classif, k=50).fit_transform(Xz, yp)  # 错误：用了全部被试的标签
    outside.append(cross_val_score(LinearSVC(class_weight="balanced"), Xsel, yp,
                                   cv=cv, scoring="balanced_accuracy").mean())
    pipe = make_pipeline(SelectKBest(f_classif, k=50), LinearSVC(class_weight="balanced"))
    inside.append(cross_val_score(pipe, Xz, yp, cv=cv, scoring="balanced_accuracy").mean())
print(f"打乱标签：选择在 CV 外 {np.mean(outside):.2f}，在 CV 内 {np.mean(inside):.2f}")
```

```text
20 次重复 5 折：平均 0.65，范围 0.55–0.75
仅用平均 FD：平衡准确率 0.71
打乱标签：选择在 CV 外 0.95，在 CV 内 0.50
```

- **小样本的误差棒很宽**：只换随机切分，平衡准确率就在 0.55 到 0.75 之间摆动。Varoquaux（2018, *NeuroImage*）指出，常见的神经影像样本量本身就意味着很大的交叉验证误差棒（100 个样本约 ±10%），而各折之间的标准误会严重低估它。
- **混杂变量本身就能“分类”**：只用平均头动一个数，平衡准确率就有 0.71，比 4950 维的连接组还高。连接组分类器学到的有多少是头动，需要专门检验。Snoek 等（2019, *NeuroImage*）的模拟与实证分析表明，常用的两种控制办法各有偏差：事后配平样本使表现偏高，回归掉混杂变量则使表现偏低，甚至显著低于随机水平。
- **在交叉验证之外做任何“看标签”的步骤都会泄漏**：标签被打乱、数据中没有任何真实信号，但如果先用全部被试挑出组间差异最大的 50 条边再做交叉验证，平衡准确率高达 0.95；把挑选放进每一折内部，回到 0.50。这是 Kriegeskorte 等（2009, *Nat Neurosci*）所说的“双重使用”（double dipping）在预测问题中的形式。

### 样本之间不独立：按组切分

交叉验证假设测试样本与训练样本相互独立。fMRI 中这一假设经常被破坏：

- 同一个 run 内相邻时间点高度自相关——以时间点为样本做解码（如 Haxby 等, 2001, *Science* 的物体类别数据）时，随机切分会让测试点的“时间邻居”留在训练集中；
- 同一被试的多次扫描、同一家庭的成员、同一站点的数据，各自共享未被建模的变异。

对策是按相关的单位分组切分：留一 run、留一被试、留一站点（`LeaveOneGroupOut` 配合 `groups=`）。代码示例页在一个不含任何真实信号的模拟数据上演示：随机 6 折的 1-近邻准确率为 0.92，留一 run 交叉验证为 0.49。用 nilearn 做按 run 分组的解码：

```python
from nilearn.decoding import Decoder
from sklearn.model_selection import LeaveOneGroupOut

decoder = Decoder(estimator="svc", mask=mask_img, standardize="zscore_sample",
                  cv=LeaveOneGroupOut(), scoring="accuracy")
decoder.fit(fmri_imgs, labels, groups=runs)   # runs：每个时间点所属的 run 编号
print(decoder.cv_scores_)                     # 每个类别一组得分，每个 run 一个
```

（这段代码在两个 nilearn 版本上用模拟影像核对过参数与输出结构。）多站点数据还要考虑站点效应：Abraham 等（2017, *NeuroImage*）在 ABIDE 的 871 名被试上，比较了在同一站点内和在未见过的站点上预测自闭症诊断，最好的流程在全部数据上达到 67% 的准确率；按站点切分的评估更接近真实的临床应用场景。

::: {.callout-warn}
**报告预测结果时至少写清**：样本量与各类人数；多数类基线；平衡准确率或 AUC，以及重复交叉验证或置换检验得到的分布；切分单位（被试、run、站点）；所有需要“拟合”的步骤（标准化、特征选择、tangent 参照点、超参数选择）都在交叉验证内部；是否检验了头动等混杂变量单独的预测能力。超参数调节要用嵌套交叉验证（内层选参数、外层评估）。
:::

## 公开数据资源与使用规范 {#open-data}

没有自己的数据，也可以先用公开数据把整套流程跑通；很多方法学结论本身就建立在公开数据之上。

| 数据 | 内容 | 规模（以出处为准） | 获取 | nilearn 接口 |
|---|---|---|---|---|
| [OpenNeuro](r-openneuro.html) | 各研究上传的 BIDS 数据（MRI、PET、MEG、EEG、iEEG 等） | 2021 年描述论文发表时已共享 600 多个数据集、2 万多名参与者（Markiewicz 等, 2021, *eLife*），此后持续增长 | 免费下载 | 发育数据集的原始数据即 ds000228 |
| [HCP](r-hcp.html) | 健康青年多模态 MRI；静息态每人 1 小时，2 mm、TR 约 0.7 s | 1200 Subjects 发布含 1206 人 | 注册并同意使用条款 | — |
| [ABIDE](r-abide.html) | 自闭症与对照的静息态 fMRI | ABIDE I：1112 份数据（自闭症 539、对照 573，7–64 岁；Di Martino 等, 2014, *Mol Psychiatry*） | 注册下载；有预处理版本 | `fetch_abide_pcp` |
| ADHD-200 | ADHD 与对照儿童青少年的静息态 fMRI（ADHD-200 Consortium, 2012, *Front Syst Neurosci*） | 多站点 | 公开下载 | `fetch_adhd`（最多 40 人的子集） |
| [UK Biobank](r-uk-biobank.html) | 中老年人群队列：多模态脑影像 + 遗传与健康记录 | 影像目标 10 万人（Miller 等, 2016, *Nat Neurosci*） | 申请制、需付费 | — |
| ABCD | 9–10 岁儿童纵向追踪，21 个站点统一采集（Casey 等, 2018, *Dev Cogn Neurosci*） | 1 万余人 | 申请制 | — |
| REST-meta-MDD | 中国 25 个研究组的抑郁症静息态 fMRI（Yan 等, 2019, *PNAS*） | 1300 名患者与 1128 名对照 | 申请制；共享的是指标图 | — |
| Haxby 2001 | 观看人脸、房屋等类别图片时的 fMRI（Haxby 等, 2001, *Science*） | 6 名被试 | 公开 | `fetch_haxby` |
| NSD | 7T 下观看数万张自然场景图片的高分辨率 fMRI（Allen 等, 2022, *Nat Neurosci*） | 少数被试、海量试次 | 申请使用 | — |

OpenNeuro 的每个数据集有编号（如 ds000228）、版本号和 DOI。除网页和 DataLad 外，公开数据集存放在不需要账号的 Amazon S3 存储桶中，可以整体同步：

```bash
aws s3 sync --no-sign-request s3://openneuro.org/ds000228 ds000228/
```

ds000228 的 `dataset_description.json` 写明许可为 PDDL，并把 Richardson 等（2018）列为应引用的文献。

### 使用公开数据的规矩

1. **数据使用协议**：许多数据需要注册、签署协议后才能下载，只能用于约定的用途，不得再分发（HCP 的部分敏感变量、UK Biobank 的全部数据都属此类）。
2. **引用**：按要求引用数据集的描述论文并致谢资助方；OpenNeuro 数据引用数据集 DOI 与版本号。
3. **隐私**：影像本身可能识别个人（见[数据格式](fmri-data-practice.data-formats.html)中的去脸）；不尝试重识别，不把多个来源的信息拼接起来推断身份。自己的数据共享前去标识化、去脸，并确认伦理批件允许共享。
4. **可复现**：记录数据集版本、下载日期、被试筛选规则和每一步的软件版本。
5. **多中心效应**：多站点数据存在扫描仪与协议差异。Yu 等（2018, *Hum Brain Mapp*）发现站点效应的大小取决于连接度量与图谱，并用 ComBat 统计协调加以校正；使用时要防止把与站点混杂的组别效应一起“协调”掉，预测模型最好按站点切分评估（见[组间比较与预测建模的统计陷阱](fmri-data-practice.group-inference-pitfalls.html)）。

## 方法部分怎么写 {#methods-reporting}

审稿人和读者需要能从方法部分**重做一遍你的分析**。OHBM 的 COBIDAS 报告（Nichols 等, 2017, *Nat Neurosci*）和更早的 fMRI 报告指南（Poldrack 等, 2008, *NeuroImage*）列出了需要报告的项目；对功能连接网络研究，最常被追问的是下面这些：

| 环节 | 必须写清 |
|---|---|
| 被试 | 纳入/排除标准；**因头动排除的人数（按组）**；最终各组人数与人口学特征 |
| 采集 | 场强、序列、TR、TE、体素大小、层数与采集顺序、时长、扫描时的状态（睁眼/闭眼/观影） |
| 预处理 | 软件与**版本号**（如 fMRIPrep 的具体版本，可直接使用其生成的方法描述文本）；标准化模板全名；是否平滑及 FWHM |
| 去噪 | 回归量清单（如 24P + 8 个白质/脑脊液参数）；是否 GSR；滤波频段；剔除坏帧的规则（FD、DVARS 阈值和最短片段长度）；每组保留帧数 |
| 质量控制 | 各组平均 FD 分布；QC-FC 及其距离依赖；视觉检查报告的标准 |
| 节点与边 | 图谱名称、分区数、版本与空间；连接定义（相关、偏相关、tangent）与协方差估计方式；Fisher $z$ |
| 网络构建 | 负权的处理；阈值方式与密度范围；加权或二值 |
| 统计 | 模型（自变量、协变量，如平均 FD、年龄、性别、站点）；多重比较校正方法与水平 |
| 预测 | 交叉验证方案与切分单位；评价指标及基线；所有拟合步骤都在交叉验证内部；置换检验 |
| 可获得性 | 数据来源与版本；代码与环境（容器镜像标签、依赖版本）；连接矩阵是否共享 |

一段可以改写的范例（以本专题的流程为例，方括号内按实际情况填写）：

> 功能像使用 fMRIPrep [版本] 预处理，标准化到 MNI152NLin2009cAsym 空间。采用 Schaefer 2018 图谱（100 个分区、7 个网络）提取各脑区平均时间序列，用 nilearn [版本] 去噪：回归 24 个头动参数（6 个刚体参数及其一阶差分和各自的平方）与 8 个白质/脑脊液参数，不做全局信号回归；剔除帧位移 > 0.5 mm 或标准化 DVARS > 1.5 的时间点以及剩余不足 5 帧的片段，保留帧数不足 50% 的被试被排除（儿童 [n] 人、成人 [n] 人）。时间序列经 0.01–0.08 Hz 带通滤波（与混杂回归正交进行）并 z 标准化，以 Ledoit–Wolf 收缩估计的 Pearson 相关构建个体功能连接矩阵并做 Fisher $z$ 变换。组间比较采用以组别为自变量、平均帧位移和年龄为协变量的逐边一般线性模型，Benjamini–Hochberg 法控制 FDR 于 0.05；作为敏感性分析，在 [其他去噪方案/图谱] 下重复全部分析。分类采用线性支持向量机（类别加权），以分层 5 折交叉验证（重复 20 次）的平衡准确率评估，并报告多数类基线与 1000 次标签置换得到的零分布。残余头动效应以 QC-FC（控制年龄与性别的偏相关）及其与脑区间距离的相关评估。

注意范例中组间比较写的是“带协变量的一般线性模型”，而不是“两样本 $t$ 检验，以平均 FD 为协变量”——后者在统计上说不通。fMRIPrep 会在输出的 `logs/` 目录中生成列出所用软件版本与参考文献的方法描述文本，可直接引用并注明来源。把分析代码、环境文件和每人的连接矩阵一并公开，别人才能真正复核结果（见[可复算的分析](reproducible-research.reproducible-analysis.html)和[网络研究的报告清单](reproducible-research.reporting-checklist.html)）。

## 数学推导与算法 {#derivations}

符号：$T$ 为时间点数，$p$ 为回归量个数，$y\in\mathbb R^T$ 为一个体素或脑区的时间序列，$X\in\mathbb R^{T\times p}$ 为设计矩阵（列满秩），$C$ 为混杂变量矩阵，$n$ 为被试数。

### A. 双伽马 HRF 与卷积

形状参数为 $a$、尺度为 $b$ 的伽马密度 $g(t;a,b)=t^{a-1}e^{-t/b}/(\Gamma(a)b^a)$ 的众数在 $(a-1)b$。SPM 的 HRF $h(t)=g(t;6,1)-\tfrac16 g(t;16,1)$ 中，正峰分量的众数在 5 s、下冲分量的众数在 15 s；相减后数值求得峰值 5.0 s、谷值 15.75 s。线性时不变系统的输出是输入与冲激响应的卷积。离散实现时，在步长 $\Delta$ 的细网格上计算

$$
x[m]=\Delta\sum_{k\ge 0}h[k]\,s[m-k],
$$

再在 $t=0,\mathrm{TR},2\,\mathrm{TR},\dots$ 处取样。线性意味着叠加：两个事件的预测响应是各自响应之和；时不变意味着事件推迟 $\delta$，响应也整体推迟 $\delta$。设计矩阵中加入 HRF 时间导数 $\partial h/\partial t$ 的理由是一阶泰勒展开：$h(t-\delta)\approx h(t)-\delta\,h'(t)$，峰值的小幅偏移可由导数回归量的系数吸收。

### B. 最小二乘、对比与 $t$ 统计量

最小化 $\lVert y-X\beta\rVert^2$，令梯度 $-2X^\top(y-X\beta)=0$ 得正规方程 $X^\top X\hat\beta=X^\top y$，即 $\hat\beta=(X^\top X)^{-1}X^\top y$。若 $\varepsilon\sim N(0,\sigma^2 I)$：

$$
\mathbb E\hat\beta=\beta,\qquad \operatorname{Var}(c^\top\hat\beta)=\sigma^2\,c^\top (X^\top X)^{-1}c .
$$

残差 $e=(I-H)y$，$H=X(X^\top X)^{-1}X^\top$ 是到 $X$ 列空间的投影，$\operatorname{tr}(I-H)=T-p$，所以 $\hat\sigma^2=\lVert e\rVert^2/(T-p)$ 无偏，且 $(T-p)\hat\sigma^2/\sigma^2\sim\chi^2_{T-p}$ 与 $\hat\beta$ 独立。于是 $t=c^\top\hat\beta/\sqrt{\hat\sigma^2 c^\top(X^\top X)^{-1}c}\sim t_{T-p}$。设计效率 $\operatorname{eff}(c)=1/[c^\top(X^\top X)^{-1}c]$ 就是对比估计方差（以 $\sigma^2$ 为单位）的倒数：回归量幅度越大、彼此越不共线，效率越高。

### C. 自相关与预白化

若 $\varepsilon\sim N(0,\sigma^2 V)$，OLS 仍无偏，但真实方差为

$$
\operatorname{Var}(c^\top\hat\beta)=\sigma^2\,c^\top (X^\top X)^{-1}X^\top V X(X^\top X)^{-1}c ,
$$

而 OLS 公式用的是 $\sigma^2 c^\top(X^\top X)^{-1}c$。以单个中心化回归量 $x$ 为例，二者之比为 $x^\top Vx/x^\top x$。对 AR(1) 噪声，$V_{ij}=\varphi^{|i-j|}/(1-\varphi^2)$（以新息方差为单位；边际方差归一后 $V_{ij}=\varphi^{|i-j|}$）。当 $x$ 变化远慢于噪声的相关时间（组块设计），$x_t\approx x_{t+k}$，于是

$$
\frac{x^\top Vx}{x^\top x}\approx\sum_{k=-\infty}^{\infty}\varphi^{|k|}=\frac{1+\varphi}{1-\varphi}.
$$

$\varphi=0.3$ 时方差被低估为原来的 $1/1.86$，$t$ 值被放大约 $\sqrt{1.86}=1.36$ 倍，名义 5% 的临界值 1.97 实际相当于 $1.97/1.36=1.45$，假阳性率约 $2\,[1-\Phi(1.45)]\approx 0.15$；$\varphi=0.5$ 时比值为 3，假阳性率约 $2\,[1-\Phi(1.97/\sqrt3)]\approx0.25$。代码示例中的模拟值 0.142 和 0.242 与此吻合。

**预白化**：取 $W$ 使 $WVW^\top=I$（如 $W=V^{-1/2}$），对 $Wy=WX\beta+W\varepsilon$ 做 OLS，得到广义最小二乘估计 $\hat\beta_{\mathrm{GLS}}=(X^\top V^{-1}X)^{-1}X^\top V^{-1}y$；由高斯–马尔可夫定理，它是最佳线性无偏估计，且 $t$ 统计量重新服从名义分布。AR(1) 的白化矩阵有显式形式：第一行乘 $\sqrt{1-\varphi^2}$，其余各行做 $y_t-\varphi y_{t-1}$。实际中 $\varphi$ 要由残差估计，估计误差使假阳性率略高于名义水平（模拟中约 6%–7%），这正是 Woolrich 等（2001）研究如何更准确地估计自相关的原因。

### D. 帧位移与 DVARS

刚体转动 $\theta$（弧度）使半径 $r$ 的球面上一点移动弧长 $s=r\theta$。Power 等（2012）取 $r=50$ mm，于是 $\mathrm{FD}_t=\sum_{j=1}^3|\Delta d_{j,t}|+50\sum_{j=1}^3|\Delta\theta_{j,t}|$；若软件以度输出转角，先乘 $\pi/180$。它是位移的 $\ell_1$ 型上界，不区分方向，因此同样的 FD 可以对应很不相同的实际体素位移。DVARS 定义为

$$
\mathrm{DVARS}_t=\sqrt{\frac1V\sum_{v=1}^{V}\big(I_{v,t}-I_{v,t-1}\big)^2}.
$$

若各体素噪声平稳，$\mathbb E[(I_{v,t}-I_{v,t-1})^2]=2\sigma_v^2(1-\rho_v)$，其中 $\rho_v$ 是一阶自相关。标准化 DVARS 用这一期望（在体素上平均后开方）去除 DVARS，使无伪迹的帧约为 1，阈值（如 1.5）才能在被试和扫描仪之间通用。

### E. 混杂回归是投影；滤波与回归的顺序

对混杂变量 $C$ 回归后的残差为

$$
e=P_C^{\perp}y,\qquad P_C^{\perp}=I-C(C^\top C)^{-1}C^\top ,
$$

$P_C^{\perp}$ 对称、幂等（$P_C^{\perp}P_C^{\perp}=P_C^{\perp}$），$e$ 与 $C$ 的每一列正交——回归就是到混杂子空间正交补上的投影。理想带通滤波也是一个投影 $F$（到通带内正弦、余弦基张成的子空间）。一般 $FP_C^{\perp}\ne P_C^{\perp}F$，于是：

- **先滤波、再用未滤波的 $C$ 回归**：$e_B=P_C^{\perp}Fy=Fy-C\hat\gamma$，其中 $C\hat\gamma$ 含有 $C$ 的全部频率成分，减去它会把阻带内的能量“加回”数据（Hallquist 等, 2013）。
- **先回归、再滤波**：$e_A=FP_C^{\perp}y$ 位于通带内，但 $(FC)^\top e_A=C^\top F P_C^{\perp}y\ne 0$，即与滤波后的混杂变量重新相关（Lindquist 等, 2019）。
- **对 $y$ 与 $C$ 做同样的滤波再回归**：$e_C=P_{FC}^{\perp}Fy$。它是 $Fy$ 与 $FC$ 的线性组合，因而在通带内；又由投影性质与 $FC$ 正交。由 Frisch–Waugh–Lovell 定理，$e_C$ 恰等于把 $y$ 一次性对 $[S, C]$ 回归的残差（$S$ 为阻带基，$F=P_S^{\perp}$）——“滤波 + 回归”被合成了一个投影，这就是 nilearn `signal.clean` 的做法。

代码示例中，三种做法的通带外能量占比分别为 0%（A）、15.9%（B）、0%（C），与滤波后混杂变量的最大相关分别为 0.173、0.667、0.000。

**剔除坏帧**与回归的关系：为每个坏帧 $k$ 加一个指示回归量 $\delta_k$（“spike regression”），由 FWL 定理，其余系数的估计等同于删去这些帧后的估计，且坏帧处残差为 0。区别在于滤波：删帧后时间采样不再均匀，Butterworth 等滤波器无法直接使用，所以 nilearn 先插补坏帧、滤波，再删帧。

**带通后剩多少自由度**：长度 $T$、采样间隔 TR 的序列，离散傅里叶频率间隔为 $1/(T\cdot\mathrm{TR})$，频带 $[f_1,f_2]$ 内约有 $(f_2-f_1)T\cdot\mathrm{TR}$ 个频率，每个频率有余弦、正弦两个分量，即约 $2(f_2-f_1)T\cdot\mathrm{TR}$ 个自由度。$T=168$、TR = 2 s、0.01–0.08 Hz 时约 47（代码示例中精确计数为 46）。每个经同样滤波的回归量再消耗约 1 个。

### F. Fisher $z$ 与有效样本量

对二元正态变量，$z=\operatorname{artanh} r$ 近似服从 $N(\operatorname{artanh}\rho,\ 1/(T-3))$（方差稳定化的推导见[脑连接组的数学推导](brain-connectome.derivations.html)）。这里的 $T$ 应理解为**独立观测数**。时间序列自相关、带通滤波和回归都会减少它：按上一节，5.6 分钟的扫描带通后只有约 46 个独立成分，再扣掉回归量，$\operatorname{SD}(z)$ 约为 $1/\sqrt{43-p}$，远大于按 168 个时间点算出的 $1/\sqrt{165}\approx0.078$。时间序列间相关的标准误另一种常用近似是 Bartlett 公式：$T_{\mathrm{eff}}\approx T/(1+2\sum_{k\ge1}\rho_x(k)\rho_y(k))$。在被试间做组比较时，单个 $z$ 的方差会进入残差，不必逐个修正；但比较不同长度、不同去噪方案得到的 $z$ 时，必须意识到它们的精度不同。

### G. Benjamini–Hochberg FDR

$m$ 个检验，$p$ 值排序为 $p_{(1)}\le\dots\le p_{(m)}$。给定水平 $q$，找最大的 $k$ 使 $p_{(k)}\le qk/m$，拒绝 $p_{(1)},\dots,p_{(k)}$ 对应的假设。设 $V$ 为错误拒绝数、$R$ 为拒绝数，Benjamini & Hochberg（1995, *J R Stat Soc B*）证明，检验统计量独立时

$$
\mathrm{FDR}=\mathbb E\!\left[\frac{V}{\max(R,1)}\right]=\frac{m_0}{m}\,q\le q ,
$$

$m_0$ 为真零假设个数。证明的关键一步：对每个真零假设 $i$，$p_i\sim U(0,1)$ 且与其余 $p$ 值独立，$\Pr(\text{拒绝 }i\text{ 且 }R=r)$ 求和后得到 $q/m$，再对 $m_0$ 个真零假设求和。正相关（PRDS）条件下结论仍成立；任意相关结构下可用更保守的 Benjamini–Yekutieli 修正（`method="by"`）。调整后的 $p$ 值为 $q_{(i)}=\min_{j\ge i}\min(1,\ m\,p_{(j)}/j)$，`scipy.stats.false_discovery_control` 返回的就是它，“$q_{(i)}<0.05$”与上面的逐步法等价。代码示例在模拟的 4950 条边上手写这一公式，与 scipy 的结果逐一核对。

### H. 平衡准确率

记正类（如儿童）比例为 $\pi$，敏感度 $\mathrm{TPR}$、特异度 $\mathrm{TNR}$，则

$$
\mathrm{Acc}=\pi\,\mathrm{TPR}+(1-\pi)\,\mathrm{TNR},\qquad \mathrm{BA}=\tfrac12(\mathrm{TPR}+\mathrm{TNR}).
$$

永远预测多数类时 $\mathrm{TPR}=1,\ \mathrm{TNR}=0$，$\mathrm{Acc}=\pi$（示例中 0.78），$\mathrm{BA}=0.5$。普通准确率对多数类的表现加权 $\pi$，当 $\pi$ 远离 0.5 时，几乎只反映多数类；平衡准确率对两类等权，随机水平恒为 0.5，与类别比例无关。二者的差 $\mathrm{Acc}-\mathrm{BA}=(\pi-\tfrac12)(\mathrm{TPR}-\mathrm{TNR})$：分类器越偏向多数类（$\mathrm{TPR}>\mathrm{TNR}$），普通准确率越虚高。

### I. 分组交叉验证为什么能防止信息泄漏

交叉验证估计的是模型对“新的、独立的样本”的误差：若测试样本 $(x,y)$ 与训练集独立，$\mathbb E[\mathrm{loss}(f_{\mathrm{train}}(x),y)]$ 就是泛化误差的无偏估计。当样本按组相关（同一 run 的相邻时间点、同一被试的多次扫描）时，随机切分使测试样本与训练集中的“同组样本”相关：在没有任何真实信号的情况下，测试点 $x_t$ 的最近邻往往是 $x_{t\pm1}$，而组块设计中它们的标签相同，于是准确率远高于随机水平（代码示例中 0.92）。把整组留作测试集（留一组交叉验证），训练集与测试集在组间独立，估计重新无偏（示例中 0.49）。

同一逻辑适用于一切“用到标签或全体样本的拟合步骤”：在全部样本上做特征选择时，被选中的特征恰恰是噪声碰巧与标签（包括测试样本的标签）对齐的那些，测试集已不再独立于训练过程。把这些步骤放进每一折的训练集内部，才符合交叉验证的前提。

## 研究前沿与开放问题 {#frontiers}

1. **去噪方法需要持续评估。** Wang 等（2024, *PLoS Comput Biol*）建立了基于 fMRIPrep 和 nilearn 的可复现去噪基准，发现剔除坏帧加 GSR 总体上效果较好，但某些策略在不同数据集、甚至不同 fMRIPrep 版本之间表现不一致，与早先的基准也不完全相同。去噪的“最佳实践”会随软件演化而变化，开放问题是怎样把这种持续评估变成领域的常规基础设施。
2. **全局信号里有多少神经成分？** GSR 能降低头动与呼吸伪迹，又改变相关分布、加重距离依赖；Murphy & Fox（2017）总结的共识是不存在揭示“真实”大脑的唯一处理方式。能否把全局信号中的神经成分与伪迹成分分开，仍未解决。
3. **多回波与新的采集方式。** 多回波 EPI 利用信号随回波时间的变化区分 BOLD 与非 BOLD 成分（Kundu 等, 2012, *NeuroImage*）；高场下基于血容量的层特异 fMRI 可以分辨皮层不同层的输入与输出（Huber 等, 2017, *Neuron*），为“有方向的”功能连接提供了新的测量途径。
4. **HRF 模型需要更新。** 快速 fMRI 观察到的响应比典型 HRF 预测的更快、更大（Lewis 等, 2016；Polimeni & Lewis, 2021），自然刺激与自发活动下 HRF 的形状是否仍可用固定模板描述，影响到卷积模型和反卷积连接方法。
5. **个体精密成像与大样本的取舍。** 对单个被试长时间、多次扫描可以描绘个体特有的功能系统边界（Laumann 等, 2015, *Neuron*），而全脑–行为关联需要数千人才能稳定复现（Marek 等, 2022, *Nature*）。临床研究应把有限的扫描时间花在更多人上，还是更长的个体扫描上，取决于研究问题，尚无统一答案。
6. **自然刺激范式的标准化。** 观影提高了依从性和个体差异的敏感度（Vanderwal 等, 2015；Finn & Bandettini, 2021），但刺激选择、内容的文化差异和刺激驱动成分的分离方法还缺少共识。

## 生物医学应用 {#biomedical}

- **术前功能定位**：美国神经病学学会的实践指南（Szaflarski 等, 2017, *Neurology*）评估了 fMRI 在癫痫术前评估中的证据：对内侧颞叶癫痫等，fMRI 可考虑作为替代颈动脉内异戊巴比妥试验（Wada 试验）确定语言优势侧的选项（C 级）；言语记忆或语言编码的 fMRI 应考虑用于预测术后言语记忆结局（B 级）。这类应用依赖单个患者的任务态激活图，因此个体水平的信度、头动和阈值选择直接影响临床判断。
- **意识障碍**：Owen 等（2006, *Science*）让一名符合植物状态诊断的患者想象打网球或在家中走动，其激活模式与健康人无法区分。Monti 等（2010, *N Engl J Med*）在 54 名意识障碍患者中发现 5 人能按指令调节脑活动，其中 1 人能用这种方式回答“是/否”问题，而床旁检查在其中两人身上未发现任何自主行为迹象。
- **精神疾病的大样本研究**：REST-meta-MDD 联盟（Yan 等, 2019）汇集国内 25 个研究组 1300 名抑郁症患者和 1128 名对照，在统一的本地预处理流程下，发现默认网络内功能连接**降低**（而非以往常报告的增高），且只见于复发性抑郁。这显示了统一流程和大样本对纠正小样本结论的价值。
- **生物标志物与可重复性**：Drysdale 等（2017, *Nat Med*）报告静息态连接可把抑郁症分为四个“生物型”并预测经颅磁刺激疗效；Dinga 等（2019, *NeuroImage Clin*）在 187 名抑郁与焦虑患者中按原流程复现，同样得到极高的典型相关和三类解，但经统计检验，相关与聚类都不显著。Woo 等（2017, *Nat Neurosci*）讨论了把脑模型发展为可用的转化标志物需要的验证步骤。对本专题而言，教训是：交叉验证、置换检验和独立样本验证不是锦上添花，而是结论能否成立的前提。
- **发育研究**：儿童头动大、配合度低，是功能连接研究中混杂最严重的人群之一（Satterthwaite 等, 2012）。观影范式、严格而事先确定的去噪与排除标准、对组间头动差异的透明报告，是发育连接组研究的基本要求；本专题的示例数据正好展示了这些问题在 40 人样本中有多大。

## 适用范围与常见误用 {#limitations}

1. **误区**：BOLD 升高就是神经元放电增加。→ **正解**：BOLD 反映血流与脱氧血红蛋白的变化，与局部场电位（输入与局部加工）关系更密切；神经血管耦合本身可因疾病、年龄和药物改变。
2. **误区**：NIfTI 头文件里的 TR 一定正确。→ **正解**：示例数据的头文件记录的 TR 是 1.0、单位未知，而真实 TR 是 2 s。滤波和建模时显式传入 BIDS 元数据中的 `RepetitionTime`。
3. **误区**：做过头动校正（配准）就不用再管头动。→ **正解**：配准只对齐图像，头动引起的信号变化依然存在；需要混杂回归、剔除坏帧，并用 QC-FC 检查残余效应。
4. **误区**：去噪越彻底越好。→ **正解**：回归量和剔除的帧都消耗自由度；5.6 分钟扫描带通后只剩约 46 个自由度。示例中不排除高头动被试的 scrubbing 反而使 QC-FC 最差。
5. **误区**：两组平均 FD 差异不显著，就不必控制头动。→ **正解**：示例中方差齐性 $t$ 检验 $p=0.15$（Welch 检验 $p=0.04$），而控制 FD 后显著边由 8 条降为 3 条。头动应进入模型并报告分组分布。
6. **误区**：先带通滤波，再回归头动参数即可。→ **正解**：回归量未经同样滤波会把噪声带回已滤掉的频段；应同时滤波或使用正交化的单一投影（nilearn `signal.clean` 已这样实现）。
7. **误区**：分类准确率 0.82 说明连接组能很好地区分两组。→ **正解**：多数类基线是 0.78；平衡准确率只有 0.65，且随切分在 0.55–0.75 之间摆动；只用头动一个特征就有 0.71。
8. **误区**：在全部样本上筛选特征、做标准化或估计组平均，再做交叉验证没关系。→ **正解**：示例中随机标签下这样做得到 0.95 的平衡准确率；所有拟合步骤必须在每一折的训练集内部完成，时间序列样本按 run 或被试分组切分。
9. **误区**：观影数据算出的连接就是静息态连接。→ **正解**：观影连接含有刺激驱动成分，两组对影片的反应不同也会表现为连接差异。
10. **误区**：用了 fMRIPrep，预处理就“标准化”了，方法部分写一句即可。→ **正解**：fMRIPrep 不做去噪、滤波和平滑，这些选择以及版本号、模板、排除标准都必须写明。

## 关联知识 {#related}

- [脑连接组：结构与功能连接](brain-connectome.html)：节点、边、阈值与图论指标的理论，本专题的连接矩阵正是它的输入。
- [动态功能连接与多层脑网络](dynamic-brain-networks.html)：把整段扫描的静态矩阵拆成随时间变化的连接，对头动和窗口长度更加敏感。
- [网络构建与统计验证](network-construction.html)：边权估计、零模型和多重比较的一般原则。
- [研究问题、可复现分析与敏感性分析](reproducible-research.html)：预注册、多元宇宙分析和计算环境，对应本专题的去噪方案比较与方法报告。
- [网络分析流程与 NetworkX 实践](analysis-workflow.html)：从矩阵到 NetworkX 图之后的计算与可视化。
- [症状网络与网络精神病学](symptom-networks.html)：同样的偏相关与正则化思想用于量表数据。
- [结果呈现与研究前沿](reporting-frontiers.html)：图表与报告结构。

## 核心文献 {#references}

### Power 等 2012：Spurious but systematic correlations in functional connectivity MRI networks arise from subject motion

- **背景**：静息态功能连接被广泛用于研究发育与疾病，但头动的影响被普遍低估。
- **核心发现**：该文（*NeuroImage*，DOI: [10.1016/j.neuroimage.2011.10.018](https://doi.org/10.1016/j.neuroimage.2011.10.018)）显示，即使经过配准和头动参数回归，头动仍在全脑造成系统性伪相关：削弱长距离相关、增强短距离相关；提出 FD 与 DVARS 两个逐帧质量指标和剔除坏帧的做法，并据此修正了作者此前关于脑发育的部分结论。
- **阅读提示**：注意 FD 的定义（50 mm 球面换算）、阈值（FD 0.5 mm、DVARS 0.5%ΔBOLD）和“前 1 帧、后 2 帧”的扩展规则，以及“随机删除同样多的帧不产生距离效应”这一对照分析。
- **思考题**：如果患者组的头动更大，你会如何设计分析，区分“疾病导致的连接改变”与“头动导致的伪连接”？

### Esteban 等 2019：fMRIPrep: a robust preprocessing pipeline for functional MRI

- **要点**：*Nature Methods*，DOI: [10.1038/s41592-018-0235-4](https://doi.org/10.1038/s41592-018-0235-4)。一条能根据输入数据自动调整、对后续分析不作预设的预处理流程，输出预处理数据、完整的混杂变量表和可视化质控报告；阅读时重点看它“做什么、不做什么”。
- **精读**：[Esteban 2019](paper-esteban2019_fmriprep.html)

### Gorgolewski 等 2016：The brain imaging data structure

- **要点**：*Scientific Data*，DOI: [10.1038/sdata.2016.44](https://doi.org/10.1038/sdata.2016.44)。用目录结构、文件命名和 JSON/TSV 元数据描述一次神经影像实验，使软件能自动识别数据；可对照本专题的目录示例理解实体、后缀、数据类型和继承原则。
- **精读**：[Gorgolewski 2016](paper-gorgolewski2016_bids.html)

### Ciric 等 2017：Benchmarking of participant-level confound regression strategies

- **背景**：去噪策略层出不穷，却缺少统一标准的比较。
- **核心发现**：该文（*NeuroImage*，DOI: [10.1016/j.neuroimage.2017.03.020](https://doi.org/10.1016/j.neuroimage.2017.03.020)）在 393 名被试中按 QC-FC、距离依赖、网络可识别性和自由度损失比较 14 种策略，揭示两种权衡：含 GSR 的策略使头动–连接关联最小但暴露距离依赖；剔除坏帧减轻距离依赖但损失更多数据。
- **阅读提示**：本专题的 QC-FC 检查直接沿用其定义（控制年龄与性别的偏相关）。
- **思考题**：对一项发育研究，你会把哪个评价标准放在首位？为什么？

### 补充文献

| 主题 | 文献 | DOI |
|---|---|---|
| BOLD 对比的发现 | Ogawa 等 1990, *PNAS* | [10.1073/pnas.87.24.9868](https://doi.org/10.1073/pnas.87.24.9868) |
| 血流与氧代谢的失耦联 | Fox & Raichle 1986, *PNAS* | [10.1073/pnas.83.4.1140](https://doi.org/10.1073/pnas.83.4.1140) |
| BOLD 的神经生理基础 | Logothetis 等 2001, *Nature* | [10.1038/35084005](https://doi.org/10.1038/35084005) |
| 线性系统检验 | Boynton 等 1996, *J Neurosci* | [10.1523/JNEUROSCI.16-13-04207.1996](https://doi.org/10.1523/JNEUROSCI.16-13-04207.1996) |
| 检测力与估计效率 | Liu 等 2001, *NeuroImage* | [10.1006/nimg.2000.0728](https://doi.org/10.1006/nimg.2000.0728) |
| 一般线性模型 | Friston 等 1994, *Hum Brain Mapp* | [10.1002/hbm.460020402](https://doi.org/10.1002/hbm.460020402) |
| 时间自相关与预白化 | Woolrich 等 2001, *NeuroImage* | [10.1006/nimg.2001.0931](https://doi.org/10.1006/nimg.2001.0931) |
| 团块推断的假阳性 | Eklund 等 2016, *PNAS* | [10.1073/pnas.1602413113](https://doi.org/10.1073/pnas.1602413113) |
| FDR | Benjamini & Hochberg 1995, *J R Stat Soc B* | [10.1111/j.2517-6161.1995.tb02031.x](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x) |
| 静息态功能连接 | Biswal 等 1995, *Magn Reson Med* | [10.1002/mrm.1910340409](https://doi.org/10.1002/mrm.1910340409) |
| Inscapes 与头动 | Vanderwal 等 2015, *NeuroImage* | [10.1016/j.neuroimage.2015.07.069](https://doi.org/10.1016/j.neuroimage.2015.07.069) |
| 示例数据 | Richardson 等 2018, *Nat Commun* | [10.1038/s41467-018-03399-2](https://doi.org/10.1038/s41467-018-03399-2) |
| 头动与发育研究 | Satterthwaite 等 2012, *NeuroImage* | [10.1016/j.neuroimage.2011.12.063](https://doi.org/10.1016/j.neuroimage.2011.12.063) |
| 24 参数模型 | Friston 等 1996, *Magn Reson Med* | [10.1002/mrm.1910350312](https://doi.org/10.1002/mrm.1910350312) |
| 36 参数模型 | Satterthwaite 等 2013, *NeuroImage* | [10.1016/j.neuroimage.2012.08.052](https://doi.org/10.1016/j.neuroimage.2012.08.052) |
| CompCor | Behzadi 等 2007, *NeuroImage* | [10.1016/j.neuroimage.2007.04.042](https://doi.org/10.1016/j.neuroimage.2007.04.042) |
| ICA-AROMA | Pruim 等 2015, *NeuroImage* | [10.1016/j.neuroimage.2015.02.064](https://doi.org/10.1016/j.neuroimage.2015.02.064) |
| 去噪流程比较 | Parkes 等 2018, *NeuroImage* | [10.1016/j.neuroimage.2017.12.073](https://doi.org/10.1016/j.neuroimage.2017.12.073) |
| 去噪的持续评估 | Wang 等 2024, *PLoS Comput Biol* | [10.1371/journal.pcbi.1011942](https://doi.org/10.1371/journal.pcbi.1011942) |
| 滤波与回归的频谱错配 | Hallquist 等 2013, *NeuroImage* | [10.1016/j.neuroimage.2013.05.116](https://doi.org/10.1016/j.neuroimage.2013.05.116) |
| 模块化流程重新引入伪迹 | Lindquist 等 2019, *Hum Brain Mapp* | [10.1002/hbm.24528](https://doi.org/10.1002/hbm.24528) |
| MRI 面部识别 | Schwarz 等 2019, *N Engl J Med* | [10.1056/NEJMc1908881](https://doi.org/10.1056/NEJMc1908881) |
| nilearn 的设计 | Abraham 等 2014, *Front Neuroinform* | [10.3389/fninf.2014.00014](https://doi.org/10.3389/fninf.2014.00014) |
| DPABI | Yan 等 2016, *Neuroinformatics* | [10.1007/s12021-016-9299-4](https://doi.org/10.1007/s12021-016-9299-4) |
| 多站点自闭症分类 | Abraham 等 2017, *NeuroImage* | [10.1016/j.neuroimage.2016.10.045](https://doi.org/10.1016/j.neuroimage.2016.10.045) |
| 交叉验证的误差棒 | Varoquaux 2018, *NeuroImage* | [10.1016/j.neuroimage.2017.06.061](https://doi.org/10.1016/j.neuroimage.2017.06.061) |
| 双重使用 | Kriegeskorte 等 2009, *Nat Neurosci* | [10.1038/nn.2303](https://doi.org/10.1038/nn.2303) |
| 解码中的混杂 | Snoek 等 2019, *NeuroImage* | [10.1016/j.neuroimage.2018.09.074](https://doi.org/10.1016/j.neuroimage.2018.09.074) |
| 协方差分析的误用 | Miller & Chapman 2001, *J Abnorm Psychol* | [10.1037/0021-843X.110.1.40](https://doi.org/10.1037/0021-843X.110.1.40) |
| 报告规范 | Nichols 等 2017, *Nat Neurosci* | [10.1038/nn.4500](https://doi.org/10.1038/nn.4500) |
| OpenNeuro | Markiewicz 等 2021, *eLife* | [10.7554/eLife.71774](https://doi.org/10.7554/eLife.71774) |
| REST-meta-MDD | Yan 等 2019, *PNAS* | [10.1073/pnas.1900390116](https://doi.org/10.1073/pnas.1900390116) |
| 术前 fMRI 指南 | Szaflarski 等 2017, *Neurology* | [10.1212/WNL.0000000000003532](https://doi.org/10.1212/WNL.0000000000003532) |
| 生物型的复现 | Dinga 等 2019, *NeuroImage Clin* | [10.1016/j.nicl.2019.101796](https://doi.org/10.1016/j.nicl.2019.101796) |

## 延伸资源 {#resources}

| 类型 | 资源 | 说明 |
|---|---|---|
| 软件 | [nilearn](r-nilearn.html)：[功能连接组教程](https://nilearn.github.io/stable/connectivity/functional_connectomes.html)、[`load_confounds_strategy` 文档](https://nilearn.github.io/stable/modules/generated/nilearn.interfaces.fmriprep.load_confounds_strategy.html) | 本专题流程的官方说明；参数以所用版本的文档为准 |
| 软件 | [fMRIPrep 文档](https://fmriprep.org/en/stable/) | 输出目录与混杂变量表的完整说明 |
| 软件 | [MRIQC 文档](https://mriqc.readthedocs.io/en/latest/) | 图像质量指标与报告 |
| 规范 | [BIDS 规范](https://bids-specification.readthedocs.io/en/stable/)、[BIDS Validator](https://bids-standard.github.io/bids-validator/) | 命名、元数据字段与合规检查 |
| 工具 | [dcm2niix](https://github.com/rordenlab/dcm2niix)、[HeuDiConv](https://heudiconv.readthedocs.io/) | DICOM 转换与自动整理成 BIDS |
| 工具 | [NiBabel](https://nipy.org/nibabel/) | Python 读写 NIfTI 等格式 |
| 工具 | [DPABI](https://rfmri.org/DPABI)、[GRETNA](r-gretna.html)、[BrainNet Viewer](r-brainnet-viewer.html) | 图形界面的静息态处理、图论分析与绘图 |
| 工具 | [SPM](https://www.fil.ion.ucl.ac.uk/spm/)、[FSL](https://fsl.fmrib.ox.ac.uk/fsl/)、[AFNI](https://afni.nimh.nih.gov/)、[CONN](https://web.conn-toolbox.org/) | 经典分析软件包 |
| 工具 | [DataLad](https://www.datalad.org/) | 数据集的版本管理与下载 |
| 数据 | [OpenNeuro](r-openneuro.html)：[ds000228](https://openneuro.org/datasets/ds000228) | 本专题示例数据的原始版本 |
| 数据 | [HCP](r-hcp.html)、[ABIDE](r-abide.html)、[UK Biobank](r-uk-biobank.html)、[ADHD-200](https://fcon_1000.projects.nitrc.org/indi/adhd200/) | 常用的大样本与疾病数据 |
| 图谱 | [Schaefer 图谱](r-schaefer-atlas.html)、[AAL](r-aal-atlas.html)、[Brainnetome](r-brainnetome-atlas.html) | 节点定义 |

## 开放问题 {#questions}

1. 你的研究中两组被试的头动很可能不同（如患者与对照、儿童与成人）。在看结果之前，写下你的去噪方案、坏帧剔除规则、被试排除标准和 QC-FC 检查方法，并说明如果排除标准导致两组人数严重失衡，你会怎样处理。
2. 观影范式提高了依从性，但引入了刺激驱动的共同成分。设想一个比较患者与对照的研究，讨论用静息态还是观影态更合适，以及怎样用被试间相关或被试间功能相关把刺激驱动成分与内在连接分开。
3. 一篇论文报告“基于静息态连接组的分类器区分患者与对照，准确率 85%”。列出你需要从方法部分核对的至少五项信息，并说明其中每一项缺失时，85% 可能高估了多少、为什么。
4. 5.6 分钟的扫描经带通滤波后只剩约 46 个自由度。如果你只能采集这么长的数据，你会在去噪方案、带通频段和连接估计方法上作出哪些调整？如果可以延长扫描，你会优先延长到多长，依据是什么？
