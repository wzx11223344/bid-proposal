#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试 bidder.py 核心功能"""

import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

# 将被测模块所在目录加入 path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import argparse

import bidder


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _isolate_data_dir(monkeypatch, tmp_path):
    """每个测试使用独立的 data 目录，避免互相影响"""
    test_data = tmp_path / "data"
    test_data.mkdir()
    monkeypatch.setattr(bidder, "DATA_DIR", test_data)
    monkeypatch.setattr(bidder, "BID_COUNTER_FILE", test_data / ".counter")
    return test_data


def _make_sample_bid(bidder_mod, bid_type="it", title="测试项目", company="测试公司",
                     amount=1000000.0, duration=90):
    """辅助创建测试标的"""
    args = argparse.Namespace(
        type=bid_type,
        name=title,
        company=company,
        amount=amount,
        duration=duration,
    )
    bidder_mod.cmd_create(args)
    db = bidder_mod._load_db()
    return db["bids"][-1]


# ===============================================================
# 测试 1: 创建 IT 投标书
# ===============================================================
def test_create_it_bid():
    """创建 IT 类型投标书，验证各字段正确"""
    bid = _make_sample_bid(bidder)
    assert bid["type"] == "it"
    assert bid["title"] == "测试项目"
    assert bid["company"] == "测试公司"
    assert bid["amount"] == 1000000.0
    assert bid["duration"] == 90
    assert bid["status"] == "draft"
    assert bid["id"].startswith("BID-")
    # 验证章节
    assert "项目背景" in bid["sections"]
    assert "技术方案" in bid["sections"]
    assert "实施计划" in bid["sections"]
    assert "团队配置" in bid["sections"]
    assert "报价明细" in bid["sections"]
    assert len(bid["sections"]) == 7


# ===============================================================
# 测试 2: 创建咨询投标书
# ===============================================================
def test_create_consulting_bid():
    """创建咨询类型投标书"""
    bid = _make_sample_bid(bidder, bid_type="consulting", title="数字化转型咨询")
    assert bid["type"] == "consulting"
    assert bid["title"] == "数字化转型咨询"
    assert "问题诊断" in bid["sections"]
    assert "分析框架" in bid["sections"]
    assert "实施方案" in bid["sections"]
    assert "交付物" in bid["sections"]
    assert "收费结构" in bid["sections"]
    assert len(bid["sections"]) == 5


# ===============================================================
# 测试 3: 创建商业计划书
# ===============================================================
def test_create_business_bid():
    """创建商业计划书类型"""
    bid = _make_sample_bid(bidder, bid_type="business", title="AI教育平台BP")
    assert bid["type"] == "business"
    assert bid["title"] == "AI教育平台BP"
    assert "执行摘要" in bid["sections"]
    assert "市场分析" in bid["sections"]
    assert "产品服务" in bid["sections"]
    assert "商业模式" in bid["sections"]
    assert "财务预测" in bid["sections"]
    assert "团队介绍" in bid["sections"]
    assert len(bid["sections"]) == 6


# ===============================================================
# 测试 4: 自动生成递增 ID
# ===============================================================
def test_auto_increment_id():
    """多次创建应生成递增 ID"""
    bid1 = _make_sample_bid(bidder, title="项目A")
    bid2 = _make_sample_bid(bidder, title="项目B")
    bid3 = _make_sample_bid(bidder, title="项目C")

    id1_num = int(bid1["id"].split("-")[1])
    id2_num = int(bid2["id"].split("-")[1])
    id3_num = int(bid3["id"].split("-")[1])

    assert id2_num == id1_num + 1
    assert id3_num == id2_num + 1


# ===============================================================
# 测试 5: List 列出所有标书
# ===============================================================
def test_list_bids(capsys):
    """list 命令应列出所有已创建的标书"""
    _make_sample_bid(bidder, title="项目A")
    _make_sample_bid(bidder, title="项目B")

    class ListArgs:
        pass

    bidder.cmd_list(ListArgs())
    captured = capsys.readouterr().out
    assert "项目A" in captured
    assert "项目B" in captured
    assert "BID-" in captured


# ===============================================================
# 测试 6: Edit 编辑字段
# ===============================================================
def test_edit_bid_field():
    """编辑标书字段应正确更新"""
    bid = _make_sample_bid(bidder, title="原名称")

    class EditArgs:
        id = bid["id"]
        field = "title"
        value = "新名称"

    bidder.cmd_edit(EditArgs())
    updated = bidder._find_bid(bid["id"])
    assert updated["title"] == "新名称"
    assert updated["updated_at"] != bid["created_at"]


# ===============================================================
# 测试 7: Edit 金额字段
# ===============================================================
def test_edit_amount_field():
    """编辑金额字段"""
    bid = _make_sample_bid(bidder, amount=1000000)

    class EditArgs:
        id = bid["id"]
        field = "amount"
        value = "5000000"

    bidder.cmd_edit(EditArgs())
    updated = bidder._find_bid(bid["id"])
    assert updated["amount"] == 5000000.0


# ===============================================================
# 测试 8: Edit 状态字段校验
# ===============================================================
def test_edit_status_validation():
    """状态字段只允许特定值"""
    bid = _make_sample_bid(bidder)

    class EditArgs:
        id = bid["id"]
        field = "status"
        value = "invalid_status"

    with pytest.raises(SystemExit):
        bidder.cmd_edit(EditArgs())


# ===============================================================
# 测试 9: 投标评分
# ===============================================================
def test_score_bid():
    """评分引擎应对标书返回正确的评分结构"""
    bid = _make_sample_bid(bidder, bid_type="it")
    result = bidder.score_bid(bid["id"])

    assert result is not None
    assert result["bid_id"] == bid["id"]
    assert 0 <= result["total_score"] <= 100
    assert "技术方案完整性" in result["dimension_scores"]
    assert len(result["suggestions"]) > 0
    assert result["grade"] in ("A+", "A", "B+", "B", "C")


# ===============================================================
# 测试 10: 评分等级映射
# ===============================================================
def test_score_grade_mapping():
    """评分等级映射正确"""
    assert bidder._score_grade(95) == "A+"
    assert bidder._score_grade(85) == "A"
    assert bidder._score_grade(75) == "B+"
    assert bidder._score_grade(65) == "B"
    assert bidder._score_grade(55) == "C"
    assert bidder._score_grade(0) == "C"


# ===============================================================
# 测试 11: 模板列表
# ===============================================================
def test_template_list(capsys):
    """template --list 应列出所有模板"""
    class TplArgs:
        action = "list"
        target = None

    bidder.cmd_template(TplArgs())
    captured = capsys.readouterr().out
    assert "IT/软件项目投标方案" in captured
    assert "咨询方案" in captured
    assert "商业计划书" in captured


# ===============================================================
# 测试 12: 模板预览
# ===============================================================
def test_template_show(capsys):
    """template --show it 应显示IT模板章节结构"""
    class TplArgs:
        action = "show"
        target = "it"

    bidder.cmd_template(TplArgs())
    captured = capsys.readouterr().out
    assert "项目背景" in captured
    assert "技术方案" in captured
    assert "成功案例" in captured


# ===============================================================
# 测试 13: HTML 生成
# ===============================================================
def test_generate_html(tmp_path):
    """generate 应生成有效的 HTML 内容"""
    bid = _make_sample_bid(bidder, title="HTML测试")

    # 直接调用 generate_html（无 Jinja2 时可能跳过）
    if not bidder._jinja_available:
        pytest.skip("Jinja2 未安装，跳过")

    html = bidder.generate_html(bid["id"])
    assert html is not None
    assert "<html" in html
    assert "HTML测试" in html
    assert "项目背景" in html


# ===============================================================
# 测试 14: HTML 生成到文件
# ===============================================================
def test_generate_html_to_file(tmp_path):
    """generate 应生成 HTML 文件"""
    bid = _make_sample_bid(bidder)

    if not bidder._jinja_available:
        pytest.skip("Jinja2 未安装，跳过")

    output = tmp_path / "output.html"
    result = bidder.generate_html(bid["id"], str(output))
    assert result is not None
    assert output.exists()
    content = output.read_text(encoding="utf-8")
    assert "<html" in content


# ===============================================================
# 测试 15: 数据持久化
# ===============================================================
def test_data_persistence():
    """创建的标书应持久化到 JSON 文件"""
    bid = _make_sample_bid(bidder, title="持久化测试")

    # 重新加载数据库
    db = bidder._load_db()
    found = any(b["id"] == bid["id"] for b in db["bids"])
    assert found


# ===============================================================
# 测试 16: 不支持的投标类型
# ===============================================================
def test_invalid_bid_type():
    """不支持的投标类型应报错退出"""
    class InvalidArgs:
        type = "invalid_type"
        name = "测试"
        company = "测试公司"
        amount = None
        duration = None

    with pytest.raises(SystemExit):
        bidder.cmd_create(InvalidArgs())
