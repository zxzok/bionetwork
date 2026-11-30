---
id: gorgolewski2016_bids
title: "The brain imaging data structure, a format for organizing and describing outputs of neuroimaging experiments"
title_zh: 脑影像数据结构：组织与描述神经影像实验数据的格式
authors: "Gorgolewski KJ, Auer T, Calhoun VD, Craddock RC, Das S, Duff EP, et al."
venue: Scientific Data
year: 2016
doi: 10.1038/sdata.2016.44
url: ""
own: false
track: 脑网络与精神疾病
lectures: [L17, L09]
level: 入门
keywords: [BIDS, 数据标准, NIfTI, JSON 元数据, 数据共享, OpenNeuro, BIDS Validator]
summary: 提出用目录结构、命名规则和 JSON/TSV 元数据组织 MRI 数据的 BIDS 标准，使数据可被人和程序直接理解。
---

## 一句话看懂

同一个实验室里，不同人存放 MRI 数据的方式都可能不一样，换个人、换个软件就得重新整理。BIDS（Brain Imaging Data Structure）规定了一套简单的约定：影像用 NIfTI 存储，扫描参数写进同名的 JSON 文件，被试信息和实验事件写成 TSV 表格，**文件夹层级和文件名本身就说明了文件是什么**。这样，数据不经人工解释就能被别人读懂，也能被自动化流程直接处理。

## 研究背景与问题

每年有数万名被试为研究接受扫描，但如何组织和描述这些数据一直没有共识：别人难以理解和复用数据，变量含义不明导致错误，软件也无法自动读取元数据或检查数据是否完整。

已有方案各有缺陷。完整的数据库管理系统对小实验室负担太重，而且多数分析软件需要的是硬盘上的文件。基于 XML 的 XCEDE 允许文件任意放置、也不规定影像格式，作者认为 XML 对非信息学背景的研究者太难用、缺乏格式细节、分析软件支持有限，因而没有被广泛采用。OpenfMRI 数据库的格式依靠固定的文件名和路径，用压缩 NIfTI 存储影像，简单实用，但不支持生理记录、弥散成像和场图，也没有多次扫描（纵向研究）的正式方案。

## 核心思想与方法

::: {.callout-def}
**BIDS 的四条核心约定**

1. **复用现成格式**：影像用 NIfTI（压缩为 `.nii.gz`）；键值型元数据用 JSON；表格型元数据用制表符分隔的 TSV，缺失值写 `n/a`。
2. **文件名即说明**：文件名由一串“键-值”对加文件类型组成，如 `sub-01_task-stopsignal_bold.nii.gz`；键和文件类型由标准预定义，值由用户选择。目录按 `sub-<标签>/[ses-<标签>/]` 和数据类型（`anat`、`func`、`dwi`、`fmap`）分层。
3. **分级的元数据要求**：只把完成基本分析所需的最少字段设为必需，其余为推荐或可选，以降低采用门槛。
4. **继承原则**：元数据文件可以放在数据集、被试、会话或单次采集四个层级，下层自动继承上层，并可覆盖上层的值。
:::

**必需与推荐的元数据**（v1.0）：结构像只需标明类型（如 T1w、T2w）；功能像必须给出任务名（静息态可写 `rest`）、以秒为单位的重复时间，以及任务中所有事件的开始时间和持续时间（`_events.tsv` 中的 `onset`、`duration` 两列）；弥散像必须提供 b 值和梯度方向文件；生理记录须给出相对于扫描开始的起始时间和采样频率。层采集时间、相位编码方向、有效回波间隔、回波时间等是**推荐**字段，缺失时相应的校正（层间时间校正、畸变校正）就无法进行。缺少必需项，验证器报错；缺少推荐项，验证器给出警告。

**原始数据与衍生数据分开**：处理结果放在单独的 `derivatives` 目录，沿用相似的目录结构，避免误改原始数据。

**示例流程**：作者以 OpenfMRI 的 ds000009 数据集（29 名被试，含结构像、弥散像和 4 个任务）演示了五步：用 dcm2niix 把 DICOM 转为 NIfTI 并生成含大部分必需与推荐字段的 JSON；按规则建目录、重命名；编写各任务的 `_events.tsv` 和根目录的 `participants.tsv`；补充任务名并编写 `dataset_description.json`；最后用 BIDS Validator 检查。

```
ds000009/                         （示意）
├── dataset_description.json
├── participants.tsv
├── task-stopsignal_bold.json      ← 数据集层面的元数据，各被试继承
└── sub-01/
    ├── anat/sub-01_T1w.nii.gz
    └── func/sub-01_task-stopsignal_bold.nii.gz（及同名 .json、_events.tsv）
```

## 主要发现

本文是标准描述而不是实验研究，“发现”是标准本身及其形成与采用情况：

1. **社区共建**：工作始于 2015 年 1 月 INCF 神经影像数据共享工作组在斯坦福的会议，初稿脱胎于 OpenfMRI 格式；之后通过社交媒体、学术会议和 SPM、FSL、FreeSurfer 等软件的邮件列表征求意见（覆盖 5000 多名研究者），2015 年 9 月 21 日发布首个候选版本，附 22 个示例数据集、验证器和 OpenfMRI 格式转换工具；随本文发表成为 1.0.0 版。
2. **验证器的设计**：除检查必需和推荐元数据外，还内置启发式规则，能发现缺失值写成 `NA`、时间单位误用毫秒、缺失扫描和被试间扫描参数不一致等问题；网页版在浏览器本地运行，数据不上传，适合不公开的敏感数据。
3. **初步采用**：OpenfMRI 自 2015 年 12 月改用 BIDS 后已发布 13 个新数据集；SciTran、QAP、MRIQC 等已支持 BIDS，C-PAC、heudiconv 等工具和 XNAT、COINS、LORIS 等数据库正在或计划加入。
4. **与自动化流程衔接**：任何 BIDS 数据集都可直接输入 MRIQC 等质控工具而无需额外元数据，这也是后来 fMRIPrep 能自动适应数据集的基础。

## 怎样读这篇论文

全文很短：先读引言，再读“创建 BIDS 数据集”五个步骤和讨论中的局限，并对照图 1 的目录树看一遍自己的数据。真正的规范细节在补充材料和在线规范中，写代码或整理数据时应以当前在线版本为准（截至 2026 年 11 月的稳定版为 1.11.2）。

## 局限与后续工作

- **格式上的折中**：为便于采用而选择 NIfTI，而 DICOM 或 HDF5 能保存更完整的元数据；元数据放在单独的 JSON 中，与数据分离，容易出错。
- **模态有限**：1.0 版只覆盖 MRI，不含 EEG、MEG、PET、动脉自旋标记和波谱。此后规范陆续扩展到 MEG（Niso 等, 2018）、EEG（Pernet 等, 2019）、颅内 EEG、PET 等，并加入了衍生数据的约定。
- **不能代替文字描述**：机器可读的描述只能补充、不能替代数据论文对研究动机和实验设计的叙述。
- **生态建设**：BIDS 的价值依赖支持它的软件。随后提出的 BIDS Apps（Gorgolewski 等, 2017）把以 BIDS 数据为输入的分析流程封装为容器，fMRIPrep 即是其中之一（[Esteban 2019](paper-esteban2019_fmriprep.html)）；公开数据平台 [OpenNeuro](r-openneuro.html) 要求数据按 BIDS 组织。

## 关联知识

- [数据格式：DICOM、NIfTI 与 BIDS](fmri-data-practice.data-formats.html)系统讲解了从扫描仪输出到 BIDS 数据集的转换；[公开数据资源与使用规范](fmri-data-practice.open-data.html)介绍了按 BIDS 组织的公开数据。
- BIDS 让预处理流程能自动读取 TR、层采集时间和场图参数，见[预处理流程](fmri-data-practice.preprocessing-pipeline.html)；方法部分应写明数据组织与验证方式，见[方法部分怎么写](fmri-data-practice.methods-reporting.html)。
- 数据与代码共享的一般原则见[数据与代码共享](reproducible-research.open-data-code.html)。

## 延伸思考

1. BIDS 只把极少数字段设为必需。这种“低门槛”设计有什么好处？对于静息态功能连接研究，哪些推荐字段缺失会直接影响结果的可信度？
2. 一批多年积累的 DICOM 数据按扫描日期分文件夹，被试信息记在 Excel 表里。请列出把它整理成 BIDS 数据集的步骤，以及最可能出错的环节。
3. 公开 BIDS 数据前，需要采取哪些去标识化措施（文件头、JSON 字段、结构像面部等）？
