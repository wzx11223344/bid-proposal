#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bidder.py — 项目投标书 / 商业计划书生成系统
==============================================
支持三种方案类型：IT/软件项目投标、咨询方案、商业计划书
提供 CLI 交互、模板渲染、评分评估、Word/PDF 导出
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 运行时配置（可通过环境变量或 --data-dir 覆盖）
# ---------------------------------------------------------------------------
_RUNTIME_DATA_DIR: Optional[Path] = None

# ---------------------------------------------------------------------------
# 常量与路径
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TEMPLATE_DIR = BASE_DIR / "templates"
DATA_DIR.mkdir(parents=True, exist_ok=True)

BID_COUNTER_FILE = DATA_DIR / ".counter"

TEMPLATE_NAMES: Dict[str, str] = {
    "it": "IT/软件项目投标方案",
    "consulting": "咨询方案",
    "business": "商业计划书",
}

# 模板章节定义
TEMPLATE_SECTIONS: Dict[str, List[str]] = {
    "it": [
        "项目背景",
        "技术方案",
        "实施计划",
        "团队配置",
        "报价明细",
        "售后服务",
        "成功案例",
    ],
    "consulting": [
        "问题诊断",
        "分析框架",
        "实施方案",
        "交付物",
        "收费结构",
    ],
    "business": [
        "执行摘要",
        "市场分析",
        "产品服务",
        "商业模式",
        "财务预测",
        "团队介绍",
    ],
}

SECTION_DEFAULTS: Dict[str, Dict[str, str]] = {
    "it": {
        "项目背景": "请填写项目背景信息，包括客户现状、项目目标、建设范围等。\n\n"
        "## 客户现状\n\n（描述客户当前业务状况和痛点）\n\n"
        "## 项目目标\n\n（描述项目需要达成的核心目标）\n\n"
        "## 建设范围\n\n（描述项目涵盖的业务范围和技术范围）",
        "技术方案": "请填写技术方案详情，包括系统架构、技术选型、关键技术路线等。\n\n"
        "## 系统架构\n\n（提供系统架构图描述和说明）\n\n"
        "## 技术选型\n\n| 技术领域 | 选型方案 | 说明 |\n|---------|---------|------|\n| 后端框架 | | |\n| 前端框架 | | |\n| 数据库 | | |\n| 中间件 | | |\n\n"
        "## 关键技术路线\n\n（描述关键技术决策和理由）",
        "实施计划": "请填写项目实施计划，包含阶段划分、时间节点、里程碑等。\n\n"
        "## 阶段划分\n\n| 阶段 | 时间 | 主要任务 | 交付物 |\n|------|------|---------|--------|\n| 阶段一 | 第1-2月 | | |\n| 阶段二 | 第3-4月 | | |\n| 阶段三 | 第5-6月 | | |\n\n"
        "## 里程碑\n\n（列出关键里程碑和时间节点）",
        "团队配置": "请填写项目团队配置信息。\n\n"
        "| 角色 | 人数 | 资历要求 | 职责 |\n|------|------|---------|------|\n| 项目经理 | 1 | PMP认证，5年以上 | 项目整体管理 |\n| 技术架构师 | 1 | 8年以上 | 技术方案设计 |\n| 开发工程师 | | | |\n| 测试工程师 | | | |\n| UI/UX设计师 | | | |",
        "报价明细": "请填写报价明细。\n\n"
        "| 项目 | 说明 | 金额（元） |\n|------|------|-----------|\n| 人力成本 | | |\n| 硬件成本 | | |\n| 软件授权 | | |\n| 运维费用 | | |\n| 管理费用 | | |\n| **合计** | | |",
        "售后服务": "请填写售后服务方案。\n\n"
        "## 服务承诺\n\n（描述服务级别承诺）\n\n"
        "## 服务范围\n\n（描述售后服务涵盖的范围）\n\n"
        "## 响应时间\n\n| 问题级别 | 响应时间 | 解决时间 |\n|---------|---------|---------|\n| P0 - 紧急 | 15分钟 | 2小时 |\n| P1 - 严重 | 30分钟 | 4小时 |\n| P2 - 一般 | 2小时 | 24小时 |\n| P3 - 低优先级 | 24小时 | 72小时 |",
        "成功案例": "请填写相关成功案例。\n\n"
        "## 案例一\n\n- **项目名称**：\n- **客户**：\n- **规模**：\n- **核心成果**：\n\n"
        "## 案例二\n\n- **项目名称**：\n- **客户**：\n- **规模**：\n- **核心成果**：",
    },
    "consulting": {
        "问题诊断": "请填写企业问题诊断分析。\n\n"
        "## 现状分析\n\n（描述企业当前状况）\n\n"
        "## 核心问题\n\n（列出识别出的核心问题）\n\n"
        "## 问题影响分析\n\n（分析问题对企业的影响）",
        "分析框架": "请填写分析框架和方法论。\n\n"
        "## 分析框架\n\n（描述采用的分析框架，如SWOT、波特五力等）\n\n"
        "## 分析方法\n\n（描述具体的分析方法）\n\n"
        "## 数据来源\n\n（说明分析数据的来源和采集方法）",
        "实施方案": "请填写咨询实施方案。\n\n"
        "## 实施路线图\n\n| 阶段 | 时间 | 核心任务 | 关键产出 |\n|------|------|---------|---------|\n| 第一阶段 | | | |\n| 第二阶段 | | | |\n| 第三阶段 | | | |\n\n"
        "## 风险管理\n\n（描述可能的风险和应对措施）",
        "交付物": "请填写交付物清单。\n\n"
        "| 序号 | 交付物 | 形式 | 时间 |\n|------|--------|------|------|\n| 1 | | | |\n| 2 | | | |\n| 3 | | | |\n| 4 | | | |\n| 5 | | | |",
        "收费结构": "请填写收费结构。\n\n"
        "## 收费方式\n\n（描述收费模式和阶段）\n\n"
        "| 阶段 | 工作内容 | 费用（元） | 支付时间 |\n|------|---------|-----------|---------|\n| 启动阶段 | | | |\n| 中期阶段 | | | |\n| 交付阶段 | | | |\n\n"
        "## 费用说明\n\n（描述费用包含和不包含的内容）",
    },
    "business": {
        "执行摘要": "请填写执行摘要。\n\n"
        "## 项目概述\n\n（一句话描述项目核心价值）\n\n"
        "## 市场机会\n\n（描述市场机会和规模）\n\n"
        "## 核心优势\n\n（列出3-5个核心竞争优势）\n\n"
        "## 融资需求\n\n- **融资金额**：\n- **出让股权**：\n- **资金用途**：",
        "市场分析": "请填写市场分析内容。\n\n"
        "## 行业概况\n\n（描述行业现状和发展趋势）\n\n"
        "## 市场规模\n\n（提供TAM/SAM/SOM数据）\n\n"
        "## 目标用户\n\n（描述目标用户画像）\n\n"
        "## 竞争分析\n\n| 竞争对手 | 优势 | 劣势 | 我们的差异化 |\n|---------|------|------|-------------|\n| | | | |\n| | | | |",
        "产品服务": "请填写产品和服务描述。\n\n"
        "## 产品概述\n\n（描述产品核心功能和价值主张）\n\n"
        "## 核心功能\n\n- 功能一：\n- 功能二：\n- 功能三：\n\n"
        "## 产品路线图\n\n| 阶段 | 时间 | 核心功能 |\n|------|------|---------|\n| MVP | | |\n| V2.0 | | |\n| V3.0 | | |",
        "商业模式": "请填写商业模式描述。\n\n"
        "## 收入模式\n\n（描述收入来源和收费方式）\n\n"
        "## 成本结构\n\n（描述主要成本构成）\n\n"
        "## 盈利模型\n\n（描述单位经济模型和盈利路径）\n\n"
        "| 指标 | 数值 |\n|------|------|\n| 客单价 | |\n| 获客成本 | |\n| 客户生命周期价值 | |\n| 毛利率 | |",
        "财务预测": "请填写财务预测数据。\n\n"
        "## 收入预测（单位：万元）\n\n"
        "| 项目 | 第1年 | 第2年 | 第3年 |\n|------|-------|-------|-------|\n| 营业收入 | | | |\n| 营业成本 | | | |\n| 毛利润 | | | |\n| 运营费用 | | | |\n| 净利润 | | | |\n\n"
        "## 关键财务指标\n\n| 指标 | 第1年 | 第2年 | 第3年 |\n|------|-------|-------|-------|\n| 毛利率 | | | |\n| 净利率 | | | |\n| CAGR | - | | |",
        "团队介绍": "请填写核心团队介绍。\n\n"
        "## 核心团队\n\n"
        "### 创始人/CEO\n\n- **背景**：\n- **经验**：\n- **职责**：\n\n"
        "### CTO\n\n- **背景**：\n- **经验**：\n- **职责**：\n\n"
        "### 其他核心成员\n\n（列出其他关键团队成员）",
    },
}

# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def _bid_id() -> str:
    """生成递增的标书编号 BID-XXX"""
    counter = 0
    if BID_COUNTER_FILE.exists():
        try:
            counter = int(BID_COUNTER_FILE.read_text().strip())
        except (ValueError, OSError):
            counter = 0
    counter += 1
    BID_COUNTER_FILE.write_text(str(counter))
    return f"BID-{counter:03d}"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def _load_db() -> Dict[str, Any]:
    db_path = DATA_DIR / "bids.json"
    if not db_path.exists():
        return {"bids": []}
    try:
        with open(db_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"bids": []}


def _save_db(db: Dict[str, Any]) -> None:
    db_path = DATA_DIR / "bids.json"
    with open(db_path, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def _find_bid(bid_id: str) -> Optional[Dict[str, Any]]:
    db = _load_db()
    for bid in db["bids"]:
        if bid["id"] == bid_id:
            return bid
    return None


def _update_bid(bid_id: str, updates: Dict[str, Any]) -> bool:
    db = _load_db()
    for bid in db["bids"]:
        if bid["id"] == bid_id:
            bid.update(updates)
            bid["updated_at"] = _now()
            _save_db(db)
            return True
    return False

# ---------------------------------------------------------------------------
# 投标评分引擎
# ---------------------------------------------------------------------------

SCORE_WEIGHTS: Dict[str, Dict[str, float]] = {
    "it": {
        "技术方案完整性": 0.30,
        "报价合理性": 0.20,
        "实施计划可行性": 0.20,
        "团队经验": 0.15,
        "售后保障": 0.15,
    },
    "consulting": {
        "技术方案完整性": 0.25,
        "报价合理性": 0.20,
        "实施计划可行性": 0.25,
        "团队经验": 0.15,
        "售后保障": 0.15,
    },
    "business": {
        "技术方案完整性": 0.25,
        "报价合理性": 0.15,
        "实施计划可行性": 0.20,
        "团队经验": 0.20,
        "售后保障": 0.20,
    },
}


def _score_section(content: str, max_score: float = 100) -> float:
    """根据章节内容的质量评分"""
    if not content or len(content.strip()) < 50:
        return 10.0
    score = 30.0
    # 字数加分
    length = len(content.strip())
    score += min(30, length / 20)
    # 包含表格加分
    if "|" in content and "---" in content:
        score += 15
    # 包含标题加分
    if re.search(r"#{1,3}\s+\S+", content):
        score += 10
    # 包含列表加分
    if re.search(r"[-*]\s+\S+", content):
        score += 10
    # 内容深度加分
    if length > 500:
        score += 5
    score = min(score, max_score)
    return round(score, 1)


def score_bid(bid_id: str) -> Optional[Dict[str, Any]]:
    """对标书进行评分评估"""
    bid = _find_bid(bid_id)
    if not bid:
        return None

    bid_type = bid["type"]
    weights = SCORE_WEIGHTS.get(bid_type, SCORE_WEIGHTS["it"])
    sections = bid.get("sections", {})

    dimension_scores: Dict[str, float] = {}
    total = 0.0
    for dim, weight in weights.items():
        # 每个维度取最相关的章节评分
        best = 10.0
        for sec_title, sec_content in sections.items():
            sec_score = _score_section(sec_content)
            if sec_score > best:
                best = sec_score
        dimension_scores[dim] = best
        total += best * weight

    total = round(total, 1)
    suggestions: List[str] = []

    # 生成改进建议
    if dimension_scores.get("技术方案完整性", 0) < 60:
        suggestions.append("技术方案内容不够详细，建议补充系统架构图和技术选型对比。")
    if dimension_scores.get("报价合理性", 0) < 60:
        suggestions.append("报价明细不够清晰，建议列出详细的费用构成。")
    if dimension_scores.get("实施计划可行性", 0) < 60:
        suggestions.append("实施计划不够具体，建议补充甘特图和里程碑节点。")
    if dimension_scores.get("团队经验", 0) < 60:
        suggestions.append("团队经验介绍不够充分，建议突出核心成员的项目经验。")
    if dimension_scores.get("售后保障", 0) < 60:
        suggestions.append("售后保障方案不够完善，建议明确服务响应时间和SLA。")
    if total < 60:
        suggestions.append("整体评分较低，建议大幅充实各章节内容。")
    elif total < 75:
        suggestions.append("整体中等，建议针对低分维度重点优化。")
    else:
        suggestions.append("整体较好，可以对薄弱环节进一步打磨。")

    return {
        "bid_id": bid_id,
        "total_score": total,
        "dimension_scores": dimension_scores,
        "weights": weights,
        "suggestions": suggestions,
        "grade": _score_grade(total),
    }


def _score_grade(score: float) -> str:
    if score >= 90:
        return "A+"
    elif score >= 80:
        return "A"
    elif score >= 70:
        return "B+"
    elif score >= 60:
        return "B"
    else:
        return "C"

# ---------------------------------------------------------------------------
# HTML 模板渲染（Jinja2）
# ---------------------------------------------------------------------------

_jinja_available = False
try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape

    _jinja_available = True
except ImportError:
    Environment = None  # type: ignore
    FileSystemLoader = None


def _get_jinja_env():
    if not _jinja_available:
        raise RuntimeError(
            "Jinja2 未安装。请运行: pip install jinja2"
        )
    return Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )


def generate_html(bid_id: str, output_path: Optional[str] = None) -> Optional[str]:
    """生成HTML投标书"""
    bid = _find_bid(bid_id)
    if not bid:
        print(f"错误：未找到标书 {bid_id}")
        return None

    bid_type = bid["type"]
    template_file = f"{bid_type}_proposal.html"
    template_path = TEMPLATE_DIR / template_file

    if not template_path.exists():
        print(f"错误：模板不存在 {template_path}")
        return None

    env = _get_jinja_env()
    template = env.get_template(template_file)

    html = template.render(
        bid=bid,
        sections=bid.get("sections", {}),
        template_name=TEMPLATE_NAMES.get(bid_type, "未知模板"),
        today=datetime.now().strftime("%Y年%m月%d日"),
    )

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print(f"HTML 已生成: {out.resolve()}")
    return html

# ---------------------------------------------------------------------------
# Word 导出（python-docx）
# ---------------------------------------------------------------------------

_docx_available = False
try:
    from docx import Document
    from docx.shared import Inches, Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn

    _docx_available = True
except ImportError:
    Document = None  # type: ignore


def export_docx(bid_id: str, output_path: str) -> bool:
    """导出为 Word (.docx) 文件"""
    if not _docx_available:
        print(
            "错误：python-docx 未安装。请运行: pip install python-docx"
        )
        return False

    bid = _find_bid(bid_id)
    if not bid:
        print(f"错误：未找到标书 {bid_id}")
        return False

    doc = Document()

    # 设置默认字体
    style = doc.styles["Normal"]
    font = style.font
    font.name = "SimSun"
    font.size = Pt(11)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")

    # ---- 封面 ----
    for _ in range(4):
        doc.add_paragraph()

    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run(bid.get("title", ""))
    run.bold = True
    run.font.size = Pt(22)
    run.font.name = "SimHei"
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "SimHei")

    doc.add_paragraph()

    type_name = TEMPLATE_NAMES.get(bid.get("type", ""), "")
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = subtitle.add_run(f"（{type_name}）")
    run2.font.size = Pt(14)
    run2.font.color.rgb = RGBColor(100, 100, 100)

    for _ in range(6):
        doc.add_paragraph()

    info_lines = [
        f"投标/编制单位：{bid.get('company', '')}",
        f"项目预算：{_format_amount(bid.get('amount', 0))}",
        f"创建日期：{bid.get('created_at', '')[:10]}",
    ]
    for line in info_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(line)
        run.font.size = Pt(12)

    doc.add_page_break()

    # ---- 目录页 ----
    toc_title = doc.add_paragraph()
    toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_toc = toc_title.add_run("目  录")
    run_toc.bold = True
    run_toc.font.size = Pt(16)
    doc.add_paragraph()

    sections = bid.get("sections", {})
    for idx, sec_title in enumerate(sections.keys(), 1):
        p = doc.add_paragraph(f"第{idx}章  {sec_title}")
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(6)

    doc.add_page_break()

    # ---- 正文 ----
    page_break_after_cover = True
    for idx, (sec_title, sec_content) in enumerate(sections.items()):
        # 章节标题
        heading = doc.add_heading(f"第{idx + 1}章  {sec_title}", level=1)
        # 内容处理：解析 Markdown 表格
        _add_rich_content(doc, sec_content)
        doc.add_paragraph()  # 间距

    # ---- 页脚 ----
    footer = doc.sections[0].footer
    footer_para = footer.paragraphs[0]
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer_para.add_run(
        f"本文件由 BidProposal System 生成  |  {datetime.now().strftime('%Y-%m-%d')}"
    )
    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = RGBColor(150, 150, 150)

    doc.save(output_path)
    print(f"Word 文档已生成: {Path(output_path).resolve()}")
    return True


def _add_rich_content(doc, content: str) -> None:
    """将 Markdown 内容添加到 Word 文档（支持表格、标题、列表）"""
    lines = content.split("\n")
    in_table = False
    table_data: List[List[str]] = []
    table_cols: int = 0

    for line in lines:
        stripped = line.strip()

        # 跳过空表头分隔行
        if re.match(r"^[\s\|]*[-]+\s*[-|]+\s*", stripped) and "|" in stripped:
            continue

        # 检测 Markdown 表格
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if not in_table:
                in_table = True
                table_data = [cells]
                table_cols = len(cells)
            else:
                table_data.append(cells)
            continue
        else:
            # 结束表格
            if in_table and table_data:
                _add_table_to_doc(doc, table_data)
                in_table = False
                table_data = []
                doc.add_paragraph()  # 表格后间距

        if not stripped:
            continue

        # 标题
        heading_match = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2)
            if level <= 2:
                h = doc.add_heading(text, level=level + 1)
            else:
                run = doc.add_paragraph().add_run(text)
                run.bold = True
            continue

        # 无序列表
        if stripped.startswith("- ") or stripped.startswith("* "):
            text = stripped[2:]
            p = doc.add_paragraph(text, style="List Bullet")
            continue

        # 有序列表
        ol_match = re.match(r"^\d+[\.\)]\s+(.+)$", stripped)
        if ol_match:
            p = doc.add_paragraph(ol_match.group(1), style="List Number")
            continue

        # 普通段落
        doc.add_paragraph(stripped)

    # 处理末尾未关闭的表格
    if in_table and table_data:
        _add_table_to_doc(doc, table_data)


def _add_table_to_doc(doc, data: List[List[str]]) -> None:
    """将表格数据添加到 Word 文档"""
    if not data:
        return
    rows = len(data)
    cols = max(len(row) for row in data)
    table = doc.add_table(rows=rows, cols=cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, row_data in enumerate(data):
        for j, cell_text in enumerate(row_data):
            if j < cols:
                cell = table.cell(i, j)
                cell.text = cell_text
                # 表头加粗
                if i == 0:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.bold = True

# ---------------------------------------------------------------------------
# PDF 导出（通过 weasyprint 转换 HTML）
# ---------------------------------------------------------------------------


def export_pdf(bid_id: str, output_path: str, html_content: Optional[str] = None) -> bool:
    """导出为 PDF（需要 weasyprint）"""
    try:
        from weasyprint import HTML  # type: ignore
    except ImportError:
        print(
            "weasyprint 未安装。PDF 导出需要安装: pip install weasyprint\n"
            "如在 Windows 上安装遇到问题，可先生成 HTML 后用浏览器打印为 PDF。"
        )
        return False

    if html_content is None:
        html_content = generate_html(bid_id)
        if not html_content:
            return False

    HTML(string=html_content).write_pdf(output_path)
    print(f"PDF 已生成: {Path(output_path).resolve()}")
    return True

# ---------------------------------------------------------------------------
# 辅助格式化
# ---------------------------------------------------------------------------


def _format_amount(amount: Optional[float]) -> str:
    if amount is None:
        return "未设置"
    return f"¥{amount:,.2f}"


def _format_duration(days: Optional[int]) -> str:
    if days is None:
        return "未设置"
    return f"{days}天"

# ---------------------------------------------------------------------------
# CLI 命令
# ---------------------------------------------------------------------------


def cmd_create(args: argparse.Namespace) -> None:
    """创建新投标书"""
    bid_type = args.type
    if bid_type not in TEMPLATE_NAMES:
        print(f"错误：不支持的投标类型 '{bid_type}'。可用类型: {', '.join(TEMPLATE_NAMES.keys())}")
        sys.exit(1)

    bid = {
        "id": _bid_id(),
        "type": bid_type,
        "title": args.name,
        "company": args.company,
        "amount": args.amount,
        "duration": args.duration,
        "status": "draft",
        "created_at": _now(),
        "updated_at": _now(),
        "sections": {},
    }

    # 按模板生成默认章节
    section_titles = TEMPLATE_SECTIONS.get(bid_type, [])
    defaults = SECTION_DEFAULTS.get(bid_type, {})
    for title in section_titles:
        bid["sections"][title] = defaults.get(title, "# " + title + "\n\n请填写内容。")

    db = _load_db()
    db["bids"].append(bid)
    _save_db(db)

    print(
        f"✅ 投标书已创建\n"
        f"   ID:      {bid['id']}\n"
        f"   标题:    {bid['title']}\n"
        f"   类型:    {TEMPLATE_NAMES[bid_type]}\n"
        f"   公司:    {bid['company']}\n"
        f"   预算:    {_format_amount(bid['amount'])}\n"
        f"   工期:    {_format_duration(bid['duration'])}"
    )


def cmd_list(args: argparse.Namespace) -> None:
    """列出所有标书"""
    db = _load_db()
    bids = db.get("bids", [])
    if not bids:
        print("暂无投标书。使用 'bidder.py create' 创建。")
        return

    print(f"{'ID':<12} {'类型':<14} {'标题':<30} {'公司':<20} {'预算':<16} {'状态':<10}")
    print("-" * 102)
    for b in bids:
        tname = TEMPLATE_NAMES.get(b.get("type", ""), b.get("type", ""))
        print(
            f"{b['id']:<12} {tname:<14} "
            f"{b['title'][:28]:<30} {b.get('company', '')[:18]:<20} "
            f"{_format_amount(b.get('amount')):<16} "
            f"{b.get('status', 'draft'):<10}"
        )


def cmd_edit(args: argparse.Namespace) -> None:
    """编辑标书字段"""
    bid = _find_bid(args.id)
    if not bid:
        print(f"错误：未找到标书 {args.id}")
        sys.exit(1)

    field = args.field
    value = args.value

    # 类型转换
    if field == "amount":
        try:
            value = float(value)
        except ValueError:
            print("错误：金额必须是数字")
            sys.exit(1)
    elif field == "duration":
        try:
            value = int(value)
        except ValueError:
            print("错误：工期必须是整数")
            sys.exit(1)

    valid_fields = {"title", "company", "amount", "duration", "status"}
    if field not in valid_fields:
        print(f"错误：不支持的字段 '{field}'。支持: {', '.join(sorted(valid_fields))}")
        sys.exit(1)

    if field == "status" and value not in ("draft", "review", "submitted", "won", "lost"):
        print("错误：状态必须是 draft / review / submitted / won / lost")
        sys.exit(1)

    success = _update_bid(args.id, {field: value})
    if success:
        print(f"✅ 已更新 {args.id} 的 '{field}' 为: {value}")
    else:
        print(f"错误：更新失败")


def cmd_generate(args: argparse.Namespace) -> None:
    """生成 HTML 投标书"""
    generate_html(args.id, args.output)


def cmd_export(args: argparse.Namespace) -> None:
    """导出投标书"""
    fmt = args.format.lower()
    output = args.output

    if fmt == "pdf":
        if not output:
            output = f"{args.id}.pdf"
        html_content = generate_html(args.id)
        if html_content:
            export_pdf(args.id, output, html_content)
    elif fmt == "docx":
        if not output:
            output = f"{args.id}.docx"
        export_docx(args.id, output)
    else:
        print(f"错误：不支持的格式 '{fmt}'。支持: pdf, docx")


def cmd_template(args: argparse.Namespace) -> None:
    """模板管理"""
    if args.action == "list":
        print("可用模板：")
        for key, name in TEMPLATE_NAMES.items():
            sections = TEMPLATE_SECTIONS.get(key, [])
            print(f"  {key:<12} {name}")
            for s in sections:
                print(f"    - {s}")
        return

    if args.action == "show":
        t = args.target
        if t not in TEMPLATE_NAMES:
            print(f"错误：不支持的模板 '{t}'。可用: {', '.join(TEMPLATE_NAMES.keys())}")
            sys.exit(1)
        print(f"模板: {TEMPLATE_NAMES[t]}")
        print(f"章节 ({len(TEMPLATE_SECTIONS[t])} 个):")
        for idx, sec in enumerate(TEMPLATE_SECTIONS[t], 1):
            print(f"  {idx}. {sec}")
        return

    print("用法: bidder.py template --list | --show <type>")


def cmd_score(args: argparse.Namespace) -> None:
    """投标评分评估"""
    result = score_bid(args.id)
    if not result:
        print(f"错误：未找到标书 {args.id}")
        sys.exit(1)

    print(f"\n{'=' * 50}")
    print(f"投标评分评估: {result['bid_id']}")
    print(f"{'=' * 50}")
    print(f"\n总分: {result['total_score']:.1f}/100  (等级: {result['grade']})")
    print(f"\n维度评分:")
    for dim, score in result["dimension_scores"].items():
        weight = result["weights"].get(dim, 0) * 100
        bar = "█" * int(score / 5) + "░" * (20 - int(score / 5))
        print(f"  {dim:<16} {bar} {score:.1f}/100 (权重 {weight:.0f}%)")
    print(f"\n改进建议:")
    for s in result["suggestions"]:
        print(f"  - {s}")
    print()

# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="📋 BidProposal — 项目投标书 / 商业计划书生成系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python bidder.py create --type it --name "XX银行核心系统升级" --company "XX科技" --amount 5000000
  python bidder.py list
  python bidder.py score --id BID-001
  python bidder.py generate --id BID-001 --output proposal.html
  python bidder.py export --id BID-001 --format docx --output proposal.docx
  python bidder.py template --list
        """,
    )
    parser.add_argument(
        "--data-dir",
        default=str(DATA_DIR),
        help="数据存储目录（默认: data/）",
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # create
    p_create = subparsers.add_parser("create", help="创建新投标书")
    p_create.add_argument("--type", required=True, choices=list(TEMPLATE_NAMES.keys()),
                          help="投标类型")
    p_create.add_argument("--name", required=True, help="项目/方案名称")
    p_create.add_argument("--company", required=True, help="投标/编制单位")
    p_create.add_argument("--amount", type=float, default=None, help="项目预算金额（元）")
    p_create.add_argument("--duration", type=int, default=None, help="计划工期（天）")

    # list
    subparsers.add_parser("list", help="列出所有投标书")

    # edit
    p_edit = subparsers.add_parser("edit", help="编辑投标书字段")
    p_edit.add_argument("--id", required=True, help="标书ID")
    p_edit.add_argument("--field", required=True, help="字段名")
    p_edit.add_argument("--value", required=True, help="新值")

    # generate
    p_gen = subparsers.add_parser("generate", help="生成HTML投标书")
    p_gen.add_argument("--id", required=True, help="标书ID")
    p_gen.add_argument("--output", default=None, help="输出文件路径")

    # export
    p_exp = subparsers.add_parser("export", help="导出投标书")
    p_exp.add_argument("--id", required=True, help="标书ID")
    p_exp.add_argument("--format", required=True, choices=["pdf", "docx"],
                       help="导出格式")
    p_exp.add_argument("--output", default=None, help="输出文件路径")

    # template
    p_tpl = subparsers.add_parser("template", help="模板管理")
    p_tpl.add_argument("--list", dest="action", action="store_const",
                       const="list", default="list",
                       help="列出可用模板")
    p_tpl.add_argument("--show", dest="target", default=None,
                       help="预览指定模板结构")

    # score
    p_score = subparsers.add_parser("score", help="投标评分评估")
    p_score.add_argument("--id", required=True, help="标书ID")

    args = parser.parse_args()

    # 如果只给了 --show 但没给 --list
    if hasattr(args, "target") and args.target:
        args.action = "show"

    if args.command is None:
        parser.print_help()
        return

    commands = {
        "create": cmd_create,
        "list": cmd_list,
        "edit": cmd_edit,
        "generate": cmd_generate,
        "export": cmd_export,
        "template": cmd_template,
        "score": cmd_score,
    }

    cmd_fn = commands.get(args.command)
    if cmd_fn:
        # 允许通过命令行覆盖 data 目录
        cli_data_dir = getattr(args, "data_dir", None)
        if cli_data_dir:
            global _RUNTIME_DATA_DIR
            _RUNTIME_DATA_DIR = Path(cli_data_dir)
            # 更新后续所有引用的常量
            import bidder as _self
            _self.DATA_DIR = Path(cli_data_dir)
            _self.BID_COUNTER_FILE = Path(cli_data_dir) / ".counter"
        cmd_fn(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
