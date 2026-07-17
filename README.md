# BidProposal — 项目投标书/商业计划书生成系统

BidProposal 是一个命令行工具，帮助商务/销售/创业人员快速生成专业的 **IT项目投标书**、**咨询方案** 和 **商业计划书**。

支持内容管理、模板渲染、评分评估、Word/HTML/PDF 导出，开箱即用。

---

## 功能特性

- **三套行业模板**：IT/软件项目投标、管理咨询方案、商业计划书
- **模板引擎**：Jinja2 + HTML，专业排版（封面 + 目录 + 页眉页脚）
- **投标评分**：基于技术方案、报价、实施计划、团队、售后五个维度的自动评分
- **多格式导出**：HTML（默认）、Word（python-docx）、PDF（weasyprint 可选）
- **JSON 存储**：所有数据持久化到本地 JSON 文件，无需数据库
- **CLI 界面**：完整的命令行交互，支持创建/编辑/列表/生成/导出/评分

---

## 快速开始

### 安装

```bash
# 克隆项目
git clone <repo-url>
cd bid-proposal

# 创建虚拟环境（推荐）
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 可选：PDF 导出支持
pip install weasyprint
```

### 基础用法

```bash
# 查看帮助
python bidder.py --help

# 1. 创建投标书
python bidder.py create --type it --name "XX银行核心系统升级" --company "XX科技" --amount 5000000

# 2. 创建咨询方案
python bidder.py create --type consulting --name "企业数字化转型咨询" --company "XX咨询"

# 3. 创建商业计划书
python bidder.py create --type business --name "AI教育平台商业计划书" --company "XX教育科技"

# 4. 列出所有标书
python bidder.py list

# 5. 编辑标书字段
python bidder.py edit --id BID-001 --field budget --value 6000000
python bidder.py edit --id BID-001 --field status --value review

# 6. 生成 HTML 投标书
python bidder.py generate --id BID-001 --output proposal.html

# 7. 导出 Word 文档
python bidder.py export --id BID-001 --format docx --output proposal.docx

# 8. 投标评分评估
python bidder.py score --id BID-001
```

---

## 命令参考

| 命令 | 说明 | 示例 |
|------|------|------|
| `create` | 创建新投标书 | `--type it --name "项目" --company "公司"` |
| `list` | 列出所有投标书 | `python bidder.py list` |
| `edit` | 编辑投标书字段 | `--id BID-001 --field title --value "新名称"` |
| `generate` | 生成 HTML 投标书 | `--id BID-001 --output out.html` |
| `export` | 导出为 PDF/DOCX | `--id BID-001 --format docx` |
| `template --list` | 列出可用模板 | `python bidder.py template --list` |
| `template --show` | 预览模板结构 | `python bidder.py template --show it` |
| `score` | 投标评分评估 | `--id BID-001` |

### create 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `--type` | string | 是 | 投标类型：`it` / `consulting` / `business` |
| `--name` | string | 是 | 项目/方案名称 |
| `--company` | string | 是 | 投标/编制单位 |
| `--amount` | float | 否 | 项目预算金额（元） |
| `--duration` | int | 否 | 计划工期（天） |

---

## 模板说明

### IT/软件项目投标方案 (`it`)

封面 + 目录，包含以下 7 个章节：

1. 项目背景 — 客户现状、项目目标、建设范围
2. 技术方案 — 系统架构、技术选型、关键技术路线
3. 实施计划 — 阶段划分、时间节点、里程碑
4. 团队配置 — 角色、人数、资历、职责
5. 报价明细 — 费用构成明细表
6. 售后服务 — 服务承诺、SLA 响应时间
7. 成功案例 — 相关项目经验

### 咨询方案 (`consulting`)

绿色主题，包含以下 5 个章节：

1. 问题诊断 — 现状分析、核心问题、影响分析
2. 分析框架 — 方法论、分析工具、数据来源
3. 实施方案 — 路线图、风险管理
4. 交付物 — 交付物清单
5. 收费结构 — 收费方式和阶段

### 商业计划书 (`business`)

紫色主题，包含以下 6 个章节：

1. 执行摘要 — 项目概述、市场机会、融资需求
2. 市场分析 — 行业概况、市场规模、竞争分析
3. 产品服务 — 产品功能、路线图
4. 商业模式 — 收入模式、成本结构、盈利模型
5. 财务预测 — 三年收入预测、关键指标
6. 团队介绍 — 核心团队成员背景

---

## 投标评分

评分引擎从 5 个维度对标书进行评估：

| 维度 | 权重（IT） | 说明 |
|------|-----------|------|
| 技术方案完整性 | 30% | 内容深度、表格使用、结构完整 |
| 报价合理性 | 20% | 报价明细清晰度、费用构成 |
| 实施计划可行性 | 20% | 阶段划分、时间节点、里程碑 |
| 团队经验 | 15% | 人员配置、资历描述 |
| 售后保障 | 15% | 服务承诺、SLA 明确度 |

输出：总分（0-100）+ 等级（A+ / A / B+ / B / C）+ 改进建议。

---

## 开发

```bash
# 安装开发依赖
pip install -r requirements.txt
pip install pytest pytest-cov flake8

# 运行测试
pytest tests/ -v

# 检查代码风格
flake8 bidder.py tests/

# 查看测试覆盖率
pytest tests/ --cov=bidder --cov-report=html
```

### 项目结构

```
bid-proposal/
├── bidder.py               # 主程序
├── templates/
│   ├── it_proposal.html    # IT/软件项目投标模板
│   ├── consulting.html     # 咨询方案模板
│   └── business_plan.html  # 商业计划书模板
├── examples/
│   └── sample_bid.json     # 示例标书数据
├── tests/
│   ├── __init__.py
│   └── test_bidder.py      # 16 个测试用例
├── data/                   # JSON 数据存储（自动创建）
├── requirements.txt
├── pyproject.toml
├── .github/workflows/ci.yml
└── README.md
```

---

## 许可证

MIT
