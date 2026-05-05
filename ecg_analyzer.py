"""
ECG心电信号快速分析工具
BioSignal Analyzer — 基于 MIT-BIH 数据库的心电信号处理
Author: enjie-Y
"""

import numpy as np
from scipy import signal
from scipy.signal import butter, filtfilt, find_peaks
import matplotlib
matplotlib.use('Agg')  # 无头环境，不弹窗
import matplotlib.pyplot as plt
import argparse
import sys
import os
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
matplotlib.rcParams['axes.unicode_minus'] = False

# ============================================================
# 1. 数据加载
# ============================================================
def load_ecg_data(source_type='mitdb', record_name='100', csv_path=None, fs_override=None):
    """
    统一数据入口，支持三种来源：
      source_type='mitdb'  → MIT-BIH在线数据库
      source_type='csv'    → 本地CSV/TXT文件
      source_type='synthetic' → 模拟信号

    CSV文件要求：一列数值（电压值），可带表头
    """
    if source_type == 'csv' and csv_path:
        return load_csv_ecg(csv_path, fs_override)
    elif source_type == 'synthetic':
        return generate_synthetic_ecg()
    else:
        return load_mitdb_ecg(record_name)


def load_csv_ecg(filepath, fs_override=None):
    """
    从CSV/TXT文件加载ECG数据。
    支持格式：
      - 单列数值（每行一个采样点）
      - 多列（默认取第一列）
      - 带标题行（自动跳过非数字行）
    """
    print(f"[*] 从本地文件加载: {filepath}")
    try:
        # 先尝试空格/Tab分隔，再尝试逗号分隔
        try:
            raw = np.loadtxt(filepath)
        except Exception:
            raw = np.genfromtxt(filepath, delimiter=',', invalid_raise=False,
                                filling_values=np.nan)
        if raw.ndim == 0:
            raw = np.array([raw])
        if raw.ndim > 1:
            raw = raw[:, 0]  # 取第一列
        data = raw[~np.isnan(raw)]  # 去掉NaN

        fs = fs_override or 360.0
        if fs_override is None:
            print(f"    [!] 未指定采样率，默认使用 {fs}Hz。如需指定：--fs 500")

        if len(data) < 10:
            raise ValueError("数据点过少（<10个），请检查文件格式")

        print(f"    [OK] 加载成功 | 采样率: {fs}Hz | 数据点: {len(data)} | 时长: {len(data)/fs:.1f}s")
        return data, fs
    except Exception as e:
        print(f"[!] CSV加载失败: {e}")
        print("[*] 回退到MIT-BIH数据库...")
        return load_mitdb_ecg('100')


def load_mitdb_ecg(record_name='100'):
    """从MIT-BIH数据库加载"""
    try:
        import wfdb
        print(f"[*] 从WFDB数据库加载记录: {record_name}")
        record = wfdb.rdrecord(record_name, pn_dir='mitdb')
        ecg_signal = record.p_signal[:, 0]
        fs = record.fs
        print(f"    [OK] 加载成功 | 采样率: {fs}Hz | 数据点: {len(ecg_signal)} | 时长: {len(ecg_signal)/fs:.1f}s")
        return ecg_signal, fs
    except Exception as e:
        print(f"[!] WFDB加载失败: {e}")
        if record_name != '100':
            print("[*] 尝试回退到默认记录100...")
            return load_mitdb_ecg('100')
        print("[*] 使用模拟ECG数据作为替代...")
        return generate_synthetic_ecg()

def generate_synthetic_ecg(duration=10, fs=360):
    """
    生成模拟ECG信号（当无法连接MIT-BIH时的备选方案）。
    参数来自：MIT-BIH Arrhythmia Database, PhysioNet
    """
    t = np.arange(0, duration, 1/fs)
    ecg = np.zeros_like(t)
    bpm = 70
    beat_interval = 60 / bpm
    beat_samples = int(beat_interval * fs)

    for beat_start in range(0, len(t) - int(0.4*fs), beat_samples):
        idx = np.arange(beat_start, min(beat_start + int(0.6*fs), len(t)))
        rel_t = t[idx] - t[beat_start]

        # P波
        p_loc = 0.08
        p_amp = 0.1
        ecg[idx] += p_amp * np.exp(-((rel_t - p_loc) ** 2) / (2 * 0.01 ** 2))

        # Q波
        q_loc = 0.16
        ecg[idx] -= 0.08 * np.exp(-((rel_t - q_loc) ** 2) / (2 * 0.005 ** 2))

        # R波
        r_loc = 0.20
        ecg[idx] += 1.2 * np.exp(-((rel_t - r_loc) ** 2) / (2 * 0.008 ** 2))

        # S波
        s_loc = 0.24
        ecg[idx] -= 0.3 * np.exp(-((rel_t - s_loc) ** 2) / (2 * 0.008 ** 2))

        # T波
        t_loc = 0.40
        ecg[idx] += 0.3 * np.exp(-((rel_t - t_loc) ** 2) / (2 * 0.015 ** 2))

    # 加噪声
    noise = 0.05 * np.random.randn(len(ecg))
    noise += 0.03 * np.sin(2 * np.pi * 50 * t)  # 50Hz工频干扰
    drift = 0.15 * np.sin(2 * np.pi * 0.3 * t)  # 基线漂移
    ecg += noise + drift

    print(f"    [OK] 生成模拟ECG | 采样率: {fs}Hz | 数据点: {len(ecg)} | 时长: {duration}s | BPM: {bpm}")
    return ecg, fs

# ============================================================
# 2. 信号预处理 — 滤波去噪
# ============================================================
def notch_filter(data, fs, freq=50.0, Q=30.0):
    """50Hz工频陷波滤波器"""
    b, a = signal.iirnotch(freq, Q, fs)
    return filtfilt(b, a, data)

def bandpass_filter(data, fs, lowcut=0.5, highcut=40.0, order=4):
    """0.5-40Hz带通巴特沃斯滤波器"""
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = butter(order, [low, high], btype='band')
    return filtfilt(b, a, data)

def preprocess_ecg(ecg, fs):
    """完整的ECG预处理管线"""
    print("[*] 开始信号预处理...")
    ecg_notch = notch_filter(ecg, fs)
    print("    [OK] 50Hz工频陷波完成")
    ecg_clean = bandpass_filter(ecg_notch, fs)
    print("    [OK] 0.5-40Hz带通滤波完成")
    return ecg_clean

# ============================================================
# 3. QRS检测 — Pan-Tompkins风格R峰检测
# ============================================================
def detect_r_peaks(ecg, fs):
    """
    Pan-Tompkins算法简化版：微分→平方→移动窗口积分→峰值检测
    参考：Pan, J., Tompkins, W. J. (1985). IEEE Trans. Biomed. Eng.
    """
    print("[*] QRS波群检测...")

    # 1. 带通滤波 (5-15Hz，突出QRS能量)
    nyq = 0.5 * fs
    b, a = butter(2, [5/nyq, 15/nyq], btype='band')
    ecg_filtered = filtfilt(b, a, ecg)

    # 2. 微分
    diff = np.diff(ecg_filtered)
    diff = np.append(diff, diff[-1])

    # 3. 平方
    squared = diff ** 2

    # 4. 移动窗口积分 (150ms窗口)
    window = int(0.15 * fs)
    integrated = np.convolve(squared, np.ones(window)/window, mode='same')

    # 5. 自适应阈值峰值检测
    threshold = 0.15 * np.max(integrated)
    peaks, properties = find_peaks(integrated, height=threshold, distance=int(0.2*fs))

    # 6. 在原始信号上精确定位R峰 (局部最大值)
    r_peaks = []
    search_window = int(0.05 * fs)  # ±50ms
    for p in peaks:
        start = max(0, p - search_window)
        end = min(len(ecg), p + search_window)
        r_peak = start + np.argmax(ecg[start:end])
        r_peaks.append(r_peak)

    r_peaks = np.array(r_peaks)
    r_peaks = np.unique(r_peaks)
    print(f"    [OK] 检测到 {len(r_peaks)} 个R峰")
    return r_peaks

# ============================================================
# 4. 心率计算
# ============================================================
def calculate_heart_rate(r_peaks, fs):
    """根据RR间期计算瞬时心率"""
    if len(r_peaks) < 2:
        return np.array([]), np.array([])

    rr_intervals = np.diff(r_peaks) / fs  # 秒
    heart_rates = 60.0 / rr_intervals  # BPM

    # 过滤异常值 (<30 或 >200 BPM)
    valid = (heart_rates > 30) & (heart_rates < 200)
    rr_valid = rr_intervals[valid]
    hr_valid = heart_rates[valid]

    mean_hr = np.mean(hr_valid) if len(hr_valid) > 0 else 0
    sdnn = np.std(rr_valid) * 1000 if len(rr_valid) > 0 else 0

    print(f"    [OK] 平均心率: {mean_hr:.1f} BPM | SDNN: {sdnn:.1f} ms")
    return hr_valid, rr_valid

# ============================================================
# 5. 可视化
# ============================================================
def visualize(ecg_raw, ecg_clean, r_peaks, fs, hr_valid, rr_valid, output_file='ecg_analysis_report.png'):
    """生成完整分析图表"""
    print("[*] 生成可视化报告...")
    t = np.arange(len(ecg_raw)) / fs
    duration = len(ecg_raw) / fs
    # 确保时间窗口不超过数据长度
    zoom_secs = min(3, duration)
    mid_sec = min(2, duration * 0.3)
    span_secs = min(5, duration - mid_sec)

    fig, axes = plt.subplots(4, 1, figsize=(14, 12))
    fig.suptitle('ECG心电信号分析报告', fontsize=18, fontweight='bold', y=0.98)

    # 图1：原始信号 vs 滤波后信号
    ax = axes[0]
    n_zoom = int(zoom_secs * fs)
    ax.plot(t[:n_zoom], ecg_raw[:n_zoom], alpha=0.5, linewidth=0.8, label='原始信号', color='#888')
    ax.plot(t[:n_zoom], ecg_clean[:n_zoom], linewidth=1.2, label='滤波后', color='#059669')
    ax.set_ylabel('幅度 (mV)')
    ax.set_title('信号预处理对比 (前3秒)', fontsize=12)
    ax.legend(loc='upper right', fontsize=9)
    ax.grid(True, alpha=0.3)

    # 图2：R峰检测结果
    ax = axes[1]
    t_mid = int(mid_sec * fs)
    t_range = slice(t_mid, t_mid + int(span_secs * fs))
    ax.plot(t[t_range], ecg_clean[t_range], linewidth=1, color='#2563eb')
    in_range = (r_peaks >= t_mid) & (r_peaks < t_mid + int(span_secs * fs))
    if np.any(in_range):
        ax.scatter(t[r_peaks][in_range], ecg_clean[r_peaks][in_range],
                   color='#dc2626', s=40, zorder=5, marker='v', label='R峰检测')
    ax.set_ylabel('幅度 (mV)')
    ax.set_title(f'R峰检测结果 (共{len(r_peaks)}个)', fontsize=12)
    ax.legend(loc='upper right', fontsize=9)
    ax.grid(True, alpha=0.3)

    # 图3：心率趋势
    ax = axes[2]
    if len(hr_valid) > 0:
        ax.plot(hr_valid, linewidth=1.2, color='#d97706')
        ax.axhline(y=np.mean(hr_valid), color='#dc2626', linestyle='--',
                   linewidth=1, label=f'平均: {np.mean(hr_valid):.1f} BPM')
        ax.set_ylabel('心率 (BPM)')
        ax.set_title('瞬时心率趋势', fontsize=12)
        ax.legend(loc='upper right', fontsize=9)
        ax.set_ylim(40, 160)
        ax.grid(True, alpha=0.3)

    # 图4：RR间期分布
    ax = axes[3]
    if len(rr_valid) > 0:
        ax.hist(rr_valid * 1000, bins=30, color='#7c3aed', alpha=0.7, edgecolor='white')
        ax.axvline(x=np.mean(rr_valid) * 1000, color='#dc2626', linestyle='--',
                   linewidth=1.5, label=f'均值: {np.mean(rr_valid)*1000:.0f}ms')
        ax.set_xlabel('RR间期 (ms)')
        ax.set_ylabel('频次')
        ax.set_title('RR间期分布', fontsize=12)
        ax.legend(loc='upper right', fontsize=9)

    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"    [OK] 报告已保存为: {output_file}")
    plt.close()
    print("    [OK] 可视化完成")

# ============================================================
# 6. 交互菜单
# ============================================================
def interactive_menu():
    """交互式菜单——双击run.bat时走这个"""
    print("=" * 55)
    print("       ECG 心电信号快速分析工具")
    print("       BioSignal Analyzer v1.0")
    print("=" * 55)
    print()
    print("  请选择数据源：")
    print("    [1] MIT-BIH 在线数据库 (Record 100)")
    print("    [2] 指定 MIT-BIH 记录号")
    print("    [3] 本地 CSV 文件")
    print("    [4] 模拟 ECG 信号（测试用）")
    print("    [q] 退出")
    print()

    choice = input("  输入选项 (1-4): ").strip()

    outfile = 'ecg_analysis_report.png'

    if choice == 'q':
        print("  再见！")
        return

    if choice == '1':
        ecg, fs = load_ecg_data('mitdb', record_name='100')

    elif choice == '2':
        rec = input("  输入MIT-BIH记录号 (如 101, 102, 103...): ").strip()
        ecg, fs = load_ecg_data('mitdb', record_name=rec)

    elif choice == '3':
        csv_path = input("  输入CSV文件路径 (如 D:\\data\\ecg.csv): ").strip()
        fs_str = input("  输入采样率Hz (如 360, 500, 1000): ").strip()
        fs = float(fs_str) if fs_str else 360.0
        ecg, fs = load_ecg_data('csv', csv_path=csv_path, fs_override=fs)

    elif choice == '4':
        dur_str = input("  模拟信号时长秒 (默认10): ").strip()
        dur = float(dur_str) if dur_str else 10
        ecg, fs = generate_synthetic_ecg(duration=dur)

    else:
        print("  无效选项，使用默认 MIT-BIH Record 100")
        ecg, fs = load_ecg_data('mitdb', record_name='100')

    print()
    print("  [*] 分析中...")
    print()

    # 预处理
    ecg_clean = preprocess_ecg(ecg, fs)
    # R峰检测
    r_peaks = detect_r_peaks(ecg_clean, fs)
    # 心率计算
    hr_valid, rr_valid = calculate_heart_rate(r_peaks, fs)
    # 可视化
    visualize(ecg, ecg_clean, r_peaks, fs, hr_valid, rr_valid, output_file=outfile)

    print()
    print("  =======================================")
    print(f"    报告已保存: {os.path.abspath(outfile)}")
    print("  =======================================")


# ============================================================
# 7. API 入口 — 供 Flask Dashboard 调用
# ============================================================
def run_analysis(record_no=100):
    """供外部调用的分析接口，返回结果字典"""
    import os as _os
    ecg, fs = load_ecg_data('mitdb', record_name=str(record_no))
    ecg_clean = preprocess_ecg(ecg, fs)
    r_peaks = detect_r_peaks(ecg_clean, fs)
    hr_valid, rr_valid = calculate_heart_rate(r_peaks, fs)

    mean_hr = float(np.mean(hr_valid)) if len(hr_valid) > 0 else 0.0
    sdnn = float(np.std(rr_valid) * 1000) if len(rr_valid) > 0 else 0.0

    out_dir = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'output')
    _os.makedirs(out_dir, exist_ok=True)
    out_file = _os.path.join(out_dir, f'ecg_report_{record_no}.png')
    visualize(ecg, ecg_clean, r_peaks, fs, hr_valid, rr_valid, output_file=out_file)

    return {
        'bpm': round(mean_hr, 1),
        'sdnn': round(sdnn, 1),
        'r_peaks': len(r_peaks),
        'plot_path': out_file,
    }


# ============================================================
# 8. 命令行入口 (python ecg_analyzer.py --csv xxx.csv --fs 500)
# ============================================================
def main():
    # 如果传了命令行参数 → 命令行模式；否则 → 交互菜单
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description='ECG心电信号快速分析工具')
        parser.add_argument('--csv', type=str, default=None)
        parser.add_argument('--record', type=str, default='100')
        parser.add_argument('--fs', type=float, default=None)
        parser.add_argument('--synthetic', action='store_true')
        parser.add_argument('--output', type=str, default='ecg_analysis_report.png')
        args = parser.parse_args()

        print("=" * 55)
        print("   ECG 心电信号快速分析工具")
        print("=" * 55)

        if args.synthetic:
            ecg, fs = generate_synthetic_ecg()
        elif args.csv:
            print(f"[*] 数据源: {args.csv}")
            ecg, fs = load_ecg_data('csv', csv_path=args.csv, fs_override=args.fs)
        else:
            print(f"[*] 数据源: MIT-BIH Record {args.record}")
            ecg, fs = load_ecg_data('mitdb', record_name=args.record)

        ecg_clean = preprocess_ecg(ecg, fs)
        r_peaks = detect_r_peaks(ecg_clean, fs)
        hr_valid, rr_valid = calculate_heart_rate(r_peaks, fs)
        visualize(ecg, ecg_clean, r_peaks, fs, hr_valid, rr_valid, output_file=args.output)
        print(f"   分析完成！报告: {args.output}")
    else:
        interactive_menu()

if __name__ == '__main__':
    main()
