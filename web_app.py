"""
ECG 心电信号分析 — Web 交互界面
启动: python web_app.py  →  浏览器 http://127.0.0.1:5001
"""

import sys, os, base64
from pathlib import Path
os.chdir(Path(__file__).parent)

from flask import Flask, render_template_string, request, jsonify
import ecg_analyzer as ecg

app = Flask(__name__)

HTML = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>ECG 心电信号分析</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#f5f5f7;
    --card:#ffffff;
    --text:#1d1d1f;
    --text2:#86868b;
    --accent:#0071e3;
    --accent-hover:#0077ed;
    --green:#34c759;
    --red:#ff3b30;
    --border:#e5e5ea;
    --shadow:0 2px 12px rgba(0,0,0,0.06);
    --shadow-lg:0 8px 30px rgba(0,0,0,0.08);
    --radius:16px;
    --radius-sm:10px;
    --font:'Noto Sans SC',-apple-system,BlinkMacSystemFont,sans-serif;
    --mono:'JetBrains Mono','SF Mono',monospace;
  }
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:var(--font);background:var(--bg);color:var(--text);min-height:100vh;-webkit-font-smoothing:antialiased}
  .nav{background:rgba(255,255,255,0.72);backdrop-filter:saturate(180%) blur(20px);-webkit-backdrop-filter:saturate(180%) blur(20px);border-bottom:1px solid var(--border);padding:0 28px;height:48px;display:flex;align-items:center;position:sticky;top:0;z-index:100}
  .nav .logo{font-size:18px;font-weight:700;color:var(--text);letter-spacing:-0.02em}
  .nav .logo span{color:var(--accent)}
  .container{max-width:960px;margin:0 auto;padding:32px 24px 48px}
  h1{font-size:32px;font-weight:700;letter-spacing:-0.02em;margin-bottom:6px}
  .subtitle{font-size:16px;color:var(--text2);margin-bottom:32px}
  .layout{display:grid;grid-template-columns:340px 1fr;gap:24px}
  .card{background:var(--card);border-radius:var(--radius);padding:24px;box-shadow:var(--shadow)}
  .card-title{font-size:13px;font-weight:600;color:var(--text2);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:16px}
  label{font-size:13px;font-weight:500;color:var(--text);display:block;margin-bottom:4px}
  select{width:100%;padding:10px 14px;border:1px solid var(--border);border-radius:var(--radius-sm);font-size:14px;font-family:var(--font);background:var(--bg);color:var(--text);appearance:none;cursor:pointer;transition:border-color 0.15s}
  select:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px rgba(0,113,227,0.12)}
  .btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:10px 22px;border-radius:20px;font-size:14px;font-weight:500;border:none;cursor:pointer;font-family:var(--font);transition:all 0.15s}
  .btn-primary{background:var(--accent);color:#fff}
  .btn-primary:hover{background:var(--accent-hover)}
  .btn-primary:active{transform:scale(0.98)}
  .metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:20px}
  .metric{background:var(--card);border-radius:var(--radius);padding:22px;box-shadow:var(--shadow);text-align:center}
  .metric .val{font-size:34px;font-weight:700;font-family:var(--mono);letter-spacing:-0.03em}
  .metric .val.accent{color:var(--accent)}.metric .val.green{color:var(--green)}
  .metric .lbl{font-size:12px;color:var(--text2);margin-top:6px}
  #preview-area{min-height:320px;display:flex;align-items:center;justify-content:center;border-radius:var(--radius);overflow:hidden}
  #preview-area img{width:100%;border-radius:var(--radius);box-shadow:var(--shadow-lg)}
  #preview-area .placeholder{color:var(--text2);font-size:14px;text-align:center;line-height:1.6}
  .status-bar{font-size:12px;color:var(--text2);margin-top:12px;min-height:18px}
  .spinner{width:20px;height:20px;border:2px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:spin 0.7s linear infinite;display:none;margin:12px auto}
  .spinner.on{display:block}
  @keyframes spin{to{transform:rotate(360deg)}}
  @media(max-width:720px){.layout{grid-template-columns:1fr}.metrics{grid-template-columns:1fr}h1{font-size:24px}}
</style>
</head>
<body>
<nav class="nav"><div class="logo"><span>ECG</span> Analyzer</div></nav>
<div class="container">
  <h1>心电信号分析</h1>
  <p class="subtitle">基于 MIT-BIH 数据库与 Pan-Tompkins 算法</p>
  <div class="layout">
    <div class="card">
      <div class="card-title">参数设置</div>
      <label>数据源</label>
      <select id="record">
        <option value="100">100 — 正常窦性心律</option>
        <option value="101">101 — 正常</option>
        <option value="103">103 — 正常</option>
        <option value="105">105 — 正常</option>
        <option value="106">106 — 正常</option>
        <option value="200">200 — 室性心律失常</option>
        <option value="201">201 — 室性心律失常</option>
        <option value="208">208 — 室性心律失常</option>
      </select>
      <div style="margin-top:24px">
        <button class="btn btn-primary" onclick="analyze()">运行分析</button>
      </div>
      <div class="spinner" id="spinner"></div>
      <div class="status-bar" id="status"></div>
    </div>
    <div id="preview-area"><div class="placeholder">选择记录号<br>点击「运行分析」开始</div></div>
  </div>
  <div class="metrics">
    <div class="metric"><div class="val accent" id="m-bpm">--</div><div class="lbl">平均心率 BPM</div></div>
    <div class="metric"><div class="val" id="m-sdnn">--</div><div class="lbl">SDNN ms</div></div>
    <div class="metric"><div class="val green" id="m-rpeaks">--</div><div class="lbl">R 峰检出数</div></div>
  </div>
</div>
<script>
async function analyze(){
  document.getElementById('spinner').classList.add('on');
  document.getElementById('status').textContent='下载 MIT-BIH 数据并分析中...';
  document.getElementById('preview-area').innerHTML='<div class="placeholder">分析中...</div>';
  try{
    const r=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({record:document.getElementById('record').value})});
    if(!r.ok){const e=await r.json();throw new Error(e.error||'Unknown')}
    const d=await r.json();
    document.getElementById('m-bpm').textContent=d.bpm;
    document.getElementById('m-sdnn').textContent=d.sdnn;
    document.getElementById('m-rpeaks').textContent=d.r_peaks;
    if(d.plot_base64){
      document.getElementById('preview-area').innerHTML='<img src="data:image/png;base64,'+d.plot_base64+'" alt="ECG Report">';
    }
    document.getElementById('status').textContent='分析完成';
  }catch(e){
    document.getElementById('status').textContent='错误: '+e.message;
    document.getElementById('preview-area').innerHTML='<div class="placeholder" style="color:var(--red)">'+e.message+'</div>';
  }finally{
    document.getElementById('spinner').classList.remove('on');
  }
}
</script>
</body>
</html>'''


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    try:
        data = request.get_json() or {}
        record = data.get("record", "100")
        result = ecg.run_analysis(record_no=int(record))

        plot_b64 = ""
        plot_path = result.get("plot_path", "")
        if plot_path and os.path.exists(plot_path):
            with open(plot_path, "rb") as f:
                plot_b64 = base64.b64encode(f.read()).decode()

        return jsonify({
            "bpm": result.get("bpm", 0),
            "sdnn": result.get("sdnn", 0),
            "r_peaks": result.get("r_peaks", 0),
            "plot_base64": plot_b64,
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=False, port=5001, host="127.0.0.1")
