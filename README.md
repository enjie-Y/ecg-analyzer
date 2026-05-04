# ECG 心电信号快速分析工具

基于 **Pan-Tompkins 算法**的心电信号自动分析工具。支持 MIT-BIH 公开数据库和本地 CSV 文件，自动完成滤波去噪、QRS 波群检测、心率计算，输出 4 面板可视化报告。

> Pan-Tompkins 算法（1985）是临床监护仪 QRS 检测的主流方案，本项目实现了其核心管线。

## 分析管线

```
原始ECG数据 → 50Hz陷波 → 0.5-40Hz带通 → 微分 → 平方
           → 移动窗口积分 → 自适应阈值 → R峰定位 → 心率/HRV → 报告
```

## 功能

- **多源数据**：MIT-BIH 数据库在线加载 / 本地 CSV / 模拟信号
- **信号预处理**：50Hz 工频陷波 + 0.5-40Hz 巴特沃斯带通滤波
- **QRS 检测**：Pan-Tompkins 算法（5-15Hz 带通 → 微分 → 平方 → 150ms 积分 → 自适应阈值）
- **心率分析**：瞬时心率趋势 + 心率变异性 SDNN
- **交互菜单**：双击运行，选数据源即出报告，无需改代码

## 快速开始

```bash
pip install -r requirements.txt
python ecg_analyzer.py
```

或**双击 `run.bat`**，在菜单中选择数据源。

### 三种模式

```bash
python ecg_analyzer.py                    # 交互菜单（推荐）
python ecg_analyzer.py --record 101       # MIT-BIH 指定记录
python ecg_analyzer.py --csv 数据.csv --fs 500  # 本地CSV
```

## 运行结果

| 指标 | MIT-BIH Record 100 (30分钟) | 测试CSV (10秒) |
|------|---------------------------|---------------|
| R峰检出海 | 1810 个 | 12 个 |
| 平均心率 | 72.0 BPM | 72.0 BPM |
| SDNN | 219.0 ms | — |

## 技术栈

- **WFDB / PhysioNet** — MIT-BIH 心律失常数据库
- **SciPy** — Butterworth 带通滤波、IIR 陷波滤波器
- **NumPy** — 信号运算、峰值检测
- **Matplotlib** — 4 面板可视化报告

## 项目结构

```
ecg-analyzer/
├── ecg_analyzer.py    # 主程序
├── run.bat            # Windows 一键启动
├── requirements.txt   # 依赖
└── README.md
```

## 适用场景

自动心电信号分析流程：从原始波形数据中智能检测QRS波群，计算瞬时心率与心率变异性，一键生成可视化诊断报告。

- 生物医学信号处理能力展示
- Python + 信号处理工程实践

## 作者

enjie-Y
