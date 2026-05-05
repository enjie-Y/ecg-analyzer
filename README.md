# ECG 心电信号快速分析工具

基于 **MIT-BIH 公开数据库**与 **Pan-Tompkins 算法**的心电信号自动分析工具。自动完成滤波去噪、QRS 波群检测、心率计算，输出 4 面板可视化报告。

## 快速开始（3 步）

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动
python ecg_analyzer.py

# 3. 在菜单中选择数据源，自动生成分析报告
```

> 首次运行会自动从 PhysioNet 下载 MIT-BIH 数据（约 10 秒），之后使用缓存。

## Web 界面（推荐）

```bash
python web_app.py
```

浏览器打开 `http://127.0.0.1:5001`，下拉选记录号，点「运行分析」即可。

## 三种运行方式

| 方式 | 命令 | 适用场景 |
|------|------|----------|
| Web 界面 | `python web_app.py` | 浏览器操作，可视化最好 |
| 交互菜单 | `python ecg_analyzer.py` | 终端菜单选择数据源 |
| 命令行 | `python ecg_analyzer.py --record 101` | 指定 MIT-BIH 记录号 |
| 本地文件 | `python ecg_analyzer.py --csv 数据.csv --fs 500` | 分析自己的 CSV 数据 |

## 分析管线

```
原始ECG → 50Hz陷波 → 0.5-40Hz带通 → 微分 → 平方
        → 150ms移动窗口积分 → 自适应阈值 → R峰定位 → 心率/HRV → 报告
```

## 示例结果

使用 MIT-BIH Record 100（30 分钟记录，360Hz 采样）：

| 指标 | 数值 |
|------|------|
| R 峰检出 | 1810 个 |
| 平均心率 | 72.0 BPM |
| SDNN | 219.0 ms |

## 技术栈

- **WFDB / PhysioNet** — MIT-BIH 心律失常数据库
- **SciPy** — Butterworth 滤波、IIR 陷波
- **NumPy** — 信号运算、峰值检测
- **Matplotlib** — 4 面板可视化报告
- **Flask** — Web 交互界面

## 项目结构

```
ecg-analyzer/
  ecg_analyzer.py    # 核心分析模块
  web_app.py         # Web 交互界面（端口 5001）
  requirements.txt   # Python 依赖
  output/            # 分析报告输出目录
```

## License

MIT

## 作者

enjie-Y
