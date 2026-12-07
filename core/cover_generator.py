"""
MCNA TikTok Cover Generator.
Generates 1080x1920 (9:16) high-resolution infographic covers for MCNA video shorts.
Matches brand identity: Plus Jakarta Sans, JetBrains Mono, 2-column comparison, teacher portrait, code block, and badges.
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from playwright.sync_api import sync_playwright


class CoverGenerator:
    def __init__(self, engine_dir: Optional[str] = None):
        if engine_dir:
            self.engine_dir = Path(engine_dir)
        else:
            bundled = Path(__file__).resolve().parent.parent / "engines" / "video"
            external = Path(r"C:\MediaMCNA\Video\_engine")
            self.engine_dir = bundled if (bundled / "cover_portrait_upscaled.png").exists() else external
        self.portrait_path = (self.engine_dir / "cover_portrait_upscaled.png").as_uri()
        self.logo_path = (self.engine_dir / "logo-mcna.png").as_uri()
        self.font_pjs = (self.engine_dir / "PJS.ttf").as_uri()
        self.font_jbm = (self.engine_dir / "JBM.ttf").as_uri()

    def generate(self, data: Dict[str, Any], output_path: str) -> str:
        """
        Renders a cover PNG based on structured metadata:
        - dept_tag: e.g. "DATA ENGINEERING"
        - kw1, vs, kw2: e.g. "SHUFFLE", "vs", "BROADCAST"
        - sub_title: e.g. "GHÉP BẢNG LỚN VÀ BẢNG NHỎ"
        - ribbon_text: e.g. "GỬI BẢNG NHỎ ĐI, ĐỪNG XÁO TRỘN CẢ BẢNG LỚN!"
        - left_col: { header, flow_nodes: [(icon, label, sub)], flow_pill, metric_label, metric_val, metric_sub, pros: [], cons: [] }
        - right_col: { header, flow_nodes: [(icon, label, sub)], flow_pill, metric_label, metric_val, metric_sub, pros: [], cons: [] }
        - center_badge: { tag, num, unit, sub }
        - code_title, code_body
        - quote_lead, quote_main
        - takeaways: [str, str, str]
        """
        dept_tag = data.get("dept_tag", "DATA ENGINEERING")
        kw1 = data.get("kw1", "SHUFFLE")
        vs = data.get("vs", "vs")
        kw2 = data.get("kw2", "BROADCAST")
        sub_title = data.get("sub_title", "TỐI ƯU HIỆU NĂNG HỆ THỐNG")
        ribbon_text = data.get("ribbon_text", "ĐỪNG LÀM THỦ CÔNG, HÃY TỐI ƯU TỰ ĐỘNG!")

        l_col = data.get("left_col", {})
        r_col = data.get("right_col", {})
        c_badge = data.get("center_badge", {"tag": "HIỆU NĂNG", "num": "10", "unit": "x", "sub": "NHANH HƠN!"})

        code_title = data.get("code_title", "Cú Pháp Tối Ưu:")
        code_body = data.get("code_body", "# Code mẫu tối ưu\npass")
        quote_lead = data.get("quote_lead", "NGUYÊN TẮC CỐT LÕI:")
        quote_main = data.get("quote_main", "Tối ưu từ thiết kế kiến trúc luôn hiệu quả hơn nâng cấp phần cứng.")
        takeaways = data.get("takeaways", ["BẮT TAY ĐÚNG CÁCH", "TỐI ƯU TÀI NGUYÊN", "KIỂM SOÁT ĐỘ TRỄ"])

        # Build Left Nodes HTML
        l_nodes_html = ""
        for idx, (icon, lbl, sub) in enumerate(l_col.get("flow_nodes", [])):
            if idx > 0:
                l_nodes_html += '<span class="flow-arrow">➔</span>'
            l_nodes_html += f"""
            <div class="step-node">
                <span class="node-icon">{icon}</span>
                <span class="node-label">{lbl}</span>
                <span class="node-sub">{sub}</span>
            </div>
            """

        # Build Right Nodes HTML
        r_nodes_html = ""
        for idx, (icon, lbl, sub) in enumerate(r_col.get("flow_nodes", [])):
            if idx > 0:
                r_nodes_html += '<span class="flow-arrow">➔</span>'
            r_nodes_html += f"""
            <div class="step-node">
                <span class="node-icon">{icon}</span>
                <span class="node-label">{lbl}</span>
                <span class="node-sub">{sub}</span>
            </div>
            """

        l_pros_html = "".join([f'<div class="feat-item"><span class="icon-check">✔</span> {p}</div>' for p in l_col.get("pros", [])])
        l_cons_html = "".join([f'<div class="feat-item"><span class="icon-cross">✖</span> {c}</div>' for c in l_col.get("cons", [])])

        r_pros_html = "".join([f'<div class="feat-item"><span class="icon-check">✔</span> {p}</div>' for p in r_col.get("pros", [])])
        r_cons_html = "".join([f'<div class="feat-item"><span class="icon-cross" style="color: #2563eb;">▸</span> {c}</div>' for c in r_col.get("cons", [])])

        t_pills_html = "".join([f"""
        <div class="takeaway-pill">
            <div class="t-num">{i+1}</div>
            <div class="t-text">{t}</div>
        </div>
        """ for i, t in enumerate(takeaways[:3])])

        html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<style>
  @font-face {{ font-family: 'Plus Jakarta Sans'; src: url('{self.font_pjs}') format('truetype'); font-weight: 100 900; }}
  @font-face {{ font-family: 'JetBrains Mono'; src: url('{self.font_jbm}') format('truetype'); font-weight: 100 900; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-font-smoothing: antialiased; }}
  body {{
    width: 1080px; height: 1920px; font-family: 'Plus Jakarta Sans', sans-serif;
    background-color: #f8faff;
    background-image: radial-gradient(#c8d2f0 1.2px, transparent 1.2px), radial-gradient(#ffffff 0%, #f0f4fc 100%);
    background-size: 32px 32px, 100% 100%;
    position: relative; overflow: hidden; color: #141b3c;
  }}
  .header {{ display: flex; justify-content: space-between; align-items: center; padding: 42px 56px 20px 56px; }}
  .logo-box {{ display: flex; align-items: center; gap: 16px; }}
  .logo-img {{ height: 64px; object-fit: contain; }}
  .logo-text {{ display: flex; flex-direction: column; }}
  .logo-title {{ font-size: 34px; font-weight: 800; color: #141b3c; line-height: 1; }}
  .logo-sub {{ font-size: 20px; font-weight: 600; color: #64748b; margin-top: 4px; }}
  .tag-box {{ display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }}
  .pill-dept {{ background: #2b2fc7; color: #ffffff; font-size: 22px; font-weight: 800; padding: 8px 24px; border-radius: 12px; }}
  .pill-note {{ border: 1.5px solid #e23e5c; color: #e23e5c; font-size: 14px; font-weight: 700; padding: 3px 14px; border-radius: 8px; background: rgba(226, 62, 92, 0.05); }}

  .title-section {{ text-align: center; padding: 15px 40px 10px 40px; }}
  .main-title {{ font-size: 80px; font-weight: 900; line-height: 1.05; font-style: italic; }}
  .main-title span.kw1 {{ color: #141b3c; }}
  .main-title span.vs {{ font-size: 52px; color: #64748b; font-style: normal; font-weight: 700; margin: 0 10px; }}
  .main-title span.kw2 {{ color: #3b30e8; }}
  .sub-title {{ font-size: 64px; font-weight: 900; color: #141b3c; margin-top: 8px; text-transform: uppercase; }}

  .ribbon-wrap {{ display: flex; justify-content: center; margin: 18px 0 28px 0; }}
  .ribbon {{
    background: linear-gradient(90deg, #1b2062 0%, #2e28a5 50%, #1b2062 100%);
    color: #ffffff; font-size: 27px; font-weight: 800; padding: 12px 42px; border-radius: 50px;
    display: flex; align-items: center; gap: 12px; text-transform: uppercase;
  }}
  .ribbon-icon {{ color: #facc15; font-size: 30px; }}

  .compare-container {{ position: relative; display: flex; justify-content: space-between; padding: 0 46px; gap: 22px; }}
  .col-card {{ flex: 1; background: #ffffff; border-radius: 26px; border: 1.5px solid #dce4f7; box-shadow: 0 10px 30px rgba(30, 41, 90, 0.05); overflow: hidden; display: flex; flex-direction: column; padding-bottom: 20px; }}
  .col-header {{ padding: 16px 20px; color: #ffffff; font-size: 24px; font-weight: 800; display: flex; align-items: center; justify-content: center; gap: 10px; text-transform: uppercase; }}
  .col-left .col-header {{ background: #192048; }}
  .col-right .col-header {{ background: linear-gradient(135deg, #3b2ee8 0%, #5748f5 100%); }}

  .flow-box {{ padding: 18px 16px; border-bottom: 1.5px solid #edf2f9; }}
  .flow-steps {{ display: flex; align-items: center; justify-content: space-between; gap: 6px; }}
  .step-node {{ flex: 1; background: #f8faff; border: 1.5px solid #d6e0f5; border-radius: 14px; padding: 10px 4px; text-align: center; display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 82px; }}
  .step-node .node-icon {{ font-size: 24px; margin-bottom: 4px; }}
  .step-node .node-label {{ font-size: 13px; font-weight: 800; color: #1e293b; line-height: 1.15; text-transform: uppercase; }}
  .step-node .node-sub {{ font-size: 11px; font-weight: 600; color: #64748b; margin-top: 2px; }}
  .flow-arrow {{ font-size: 22px; font-weight: 900; color: #94a3b8; }}
  .flow-pill {{ margin-top: 14px; background: #f1f5f9; border-radius: 8px; padding: 7px 12px; font-size: 14px; font-weight: 700; color: #475569; text-align: center; border: 1px dashed #cbd5e1; }}
  .col-right .flow-pill {{ background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; }}

  .metric-box {{ padding: 18px 16px 14px 16px; text-align: center; }}
  .metric-label {{ font-size: 15px; font-weight: 800; color: #64748b; text-transform: uppercase; letter-spacing: 0.8px; }}
  .metric-value {{ font-size: 60px; font-weight: 900; line-height: 1; margin: 6px 0; }}
  .metric-red {{ color: #dc2626; }}
  .metric-green {{ color: #16a34a; }}
  .metric-sub {{ font-size: 16px; font-weight: 700; color: #64748b; }}

  .feature-box {{ padding: 0 16px; display: flex; flex-direction: column; gap: 12px; }}
  .feat-card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 14px; padding: 12px 14px; }}
  .feat-title {{ font-size: 16px; font-weight: 800; color: #0f172a; display: flex; align-items: center; gap: 6px; margin-bottom: 8px; text-transform: uppercase; }}
  .feat-item {{ display: flex; align-items: flex-start; gap: 8px; font-size: 14px; font-weight: 600; color: #334155; line-height: 1.35; margin-bottom: 6px; }}
  .feat-item:last-child {{ margin-bottom: 0; }}
  .icon-check {{ color: #16a34a; font-size: 14px; font-weight: 900; }}
  .icon-cross {{ color: #dc2626; font-size: 14px; font-weight: 900; }}

  .center-badge-wrap {{ position: absolute; left: 50%; top: 250px; transform: translate(-50%, 0); z-index: 20; display: flex; align-items: center; gap: 8px; }}
  .center-badge {{
    width: 172px; height: 172px; background: radial-gradient(circle at 35% 35%, #4637f0, #1c1568);
    border-radius: 50%; border: 5px solid #ffffff; box-shadow: 0 14px 32px rgba(28, 21, 104, 0.45);
    display: flex; flex-direction: column; align-items: center; justify-content: center; color: #ffffff; text-align: center; padding: 10px;
  }}
  .badge-tag {{ font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: 1px; opacity: 0.9; }}
  .badge-num {{ font-size: 58px; font-weight: 900; line-height: 0.95; color: #ffffff; }}
  .badge-num span {{ color: #facc15; }}
  .badge-sub {{ font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.5px; margin-top: 2px; }}
  .arrow-left {{ font-size: 32px; color: #dc2626; font-weight: 900; }}
  .arrow-right {{ font-size: 32px; color: #16a34a; font-weight: 900; }}

  .bottom-section {{ display: flex; padding: 24px 46px 0 46px; gap: 20px; position: relative; height: 330px; }}
  .code-card {{ width: 320px; background: #ffffff; border-radius: 22px; border: 1.5px solid #dce4f7; padding: 16px; display: flex; flex-direction: column; }}
  .code-dots {{ display: flex; gap: 6px; margin-bottom: 12px; }}
  .c-dot {{ width: 10px; height: 10px; border-radius: 50%; }}
  .dot-r {{ background: #ef4444; }} .dot-y {{ background: #f59e0b; }} .dot-g {{ background: #10b981; }}
  .code-title {{ font-size: 14px; font-weight: 800; color: #0f172a; margin-bottom: 8px; text-transform: uppercase; }}
  .code-body {{ background: #0f172a; border-radius: 12px; padding: 12px; font-family: 'JetBrains Mono', monospace; font-size: 13px; color: #cbd5e1; line-height: 1.5; flex: 1; }}

  .quote-card {{
    width: 640px; background: #141b3c; border-radius: 22px; padding: 24px 210px 24px 28px;
    color: #ffffff; box-shadow: 0 12px 30px rgba(20, 27, 60, 0.3); display: flex; flex-direction: column; justify-content: space-between; position: relative; z-index: 5;
  }}
  .quote-icon {{ font-size: 40px; color: #818cf8; line-height: 1; margin-bottom: 4px; font-family: Georgia, serif; }}
  .quote-lead {{ font-size: 16px; font-weight: 800; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px; }}
  .quote-main {{ font-size: 19px; font-weight: 800; line-height: 1.35; color: #ffffff; }}

  .portrait-wrap {{ position: absolute; right: 5px; bottom: -15px; width: 340px; height: 440px; z-index: 10; pointer-events: none; }}
  .portrait-img {{ width: 100%; height: 100%; object-fit: contain; object-position: bottom right; filter: drop-shadow(0 14px 28px rgba(0, 0, 0, 0.25)); }}

  .takeaways-bar {{ display: flex; justify-content: space-between; padding: 20px 46px 0 46px; gap: 16px; z-index: 5; position: relative; }}
  .takeaway-pill {{ flex: 1; background: #ffffff; border: 1.5px solid #dce4f7; border-radius: 16px; padding: 12px 14px; display: flex; align-items: center; gap: 12px; }}
  .t-num {{ width: 32px; height: 32px; border-radius: 50%; background: #eef2ff; color: #3b2ee8; font-size: 16px; font-weight: 800; display: flex; align-items: center; justify-content: center; border: 1.5px solid #c7d2fe; }}
  .t-text {{ font-size: 15px; font-weight: 800; color: #1e293b; text-transform: uppercase; }}

  .footer {{ position: absolute; bottom: 0; left: 0; right: 0; height: 80px; background: #141b3c; color: #ffffff; display: flex; justify-content: space-between; align-items: center; padding: 0 56px; font-size: 21px; font-weight: 700; }}
  .f-item {{ display: flex; align-items: center; gap: 10px; }}
  .f-div {{ color: #475569; font-size: 20px; }}
</style>
</head>
<body>
  <div class="header">
    <div class="logo-box">
      <img src="{self.logo_path}" class="logo-img">
      <div class="logo-text"><span class="logo-title">MCNA</span><span class="logo-sub">Technology School</span></div>
    </div>
    <div class="tag-box"><div class="pill-dept">{dept_tag}</div><div class="pill-note">SỐ LIỆU MINH HỌA</div></div>
  </div>

  <div class="title-section">
    <div class="main-title"><span class="kw1">{kw1}</span><span class="vs">{vs}</span><span class="kw2">{kw2}</span></div>
    <div class="sub-title">{sub_title}</div>
  </div>

  <div class="ribbon-wrap"><div class="ribbon"><span class="ribbon-icon">⚡</span><span>{ribbon_text}</span></div></div>

  <div class="compare-container">
    <div class="col-card col-left">
      <div class="col-header"><span>{l_col.get('header', 'MẶC ĐỊNH')}</span></div>
      <div class="flow-box"><div class="flow-steps">{l_nodes_html}</div><div class="flow-pill">{l_col.get('flow_pill', '')}</div></div>
      <div class="metric-box"><div class="metric-label">{l_col.get('metric_label', '')}</div><div class="metric-value metric-red">{l_col.get('metric_val', '')}</div><div class="metric-sub">{l_col.get('metric_sub', '')}</div></div>
      <div class="feature-box">
        <div class="feat-card"><div class="feat-title">📊 ƯU ĐIỂM</div>{l_pros_html}</div>
        <div class="feat-card"><div class="feat-title" style="color: #dc2626;">⚠️ HẠN CHẾ</div>{l_cons_html}</div>
      </div>
    </div>

    <div class="col-card col-right">
      <div class="col-header"><span>{r_col.get('header', 'TỐI ƯU')}</span></div>
      <div class="flow-box"><div class="flow-steps">{r_nodes_html}</div><div class="flow-pill">{r_col.get('flow_pill', '')}</div></div>
      <div class="metric-box"><div class="metric-label">{r_col.get('metric_label', '')}</div><div class="metric-value metric-green">{r_col.get('metric_val', '')}</div><div class="metric-sub">{r_col.get('metric_sub', '')}</div></div>
      <div class="feature-box">
        <div class="feat-card"><div class="feat-title">📊 ƯU ĐIỂM</div>{r_pros_html}</div>
        <div class="feat-card"><div class="feat-title" style="color: #2563eb;">🎯 THÁCH THỨC</div>{r_cons_html}</div>
      </div>
    </div>

    <div class="center-badge-wrap">
      <span class="arrow-left">◀</span>
      <div class="center-badge">
        <span class="badge-tag">{c_badge.get('tag', 'TIẾT KIỆM')}</span>
        <span class="badge-num">{c_badge.get('num', '10')}<span>{c_badge.get('unit', 'x')}</span></span>
        <span class="badge-sub">{c_badge.get('sub', 'HIỆU NĂNG')}</span>
      </div>
      <span class="arrow-right">▶</span>
    </div>
  </div>

  <div class="bottom-section">
    <div class="code-card">
      <div class="code-dots"><div class="c-dot dot-r"></div><div class="c-dot dot-y"></div><div class="c-dot dot-g"></div></div>
      <div class="code-title">{code_title}</div>
      <div class="code-body">{code_body}</div>
    </div>
    <div class="quote-card">
      <div class="quote-icon">“</div>
      <div class="quote-lead">{quote_lead}</div>
      <div class="quote-main">{quote_main}</div>
    </div>
    <div class="portrait-wrap"><img src="{self.portrait_path}" class="portrait-img"></div>
  </div>

  <div class="takeaways-bar">{t_pills_html}</div>

  <div class="footer">
    <div class="f-item"><span>🌐</span><span>mcna.vn</span></div>
    <div class="f-div">|</div>
    <div class="f-item"><span>🎓</span><span>MCNA Technology School</span></div>
    <div class="f-div">|</div>
    <div class="f-item"><span>📞</span><span>0939.866.825</span></div>
  </div>
</body>
</html>
"""
        out_file = Path(output_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        temp_html = out_file.parent / f"temp_{out_file.stem}.html"
        with open(temp_html, "w", encoding="utf-8") as f:
            f.write(html)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.goto(temp_html.as_uri(), wait_until="networkidle")
            page.screenshot(path=str(out_file))
            browser.close()

        if temp_html.exists():
            try:
                temp_html.unlink()
            except Exception:
                pass

        return output_path
