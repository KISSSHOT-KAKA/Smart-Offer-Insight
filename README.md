# Paddle OCR Offer Analysis System

基于 `Streamlit + PaddleOCR + LLM + PostgreSQL` 的 Offer 智能解析项目。系统可以对图片或 PDF 格式的 Offer 文件进行 OCR 识别、结构化信息提取、结果可视化展示，并支持导出 Excel 与自然语言查询数据库。

## 项目功能

### 1. Offer 文件上传与批量处理
- 支持上传多个 Offer 文件。
- 支持图片格式：`png`、`jpg`、`jpeg`。
- 支持 PDF 格式，并可按页解析 PDF 内容。

### 2. OCR 文字识别
- 使用 `PaddleOCR` 提取 Offer 文件中的文本信息。
- 对图片和 PDF 转图片后的页面执行 OCR。
- 适用于中英文混合场景。

### 3. 大模型结构化信息提取
- 将 OCR 结果发送给大模型进行语义理解与字段抽取。
- 目前重点提取的字段包括：
  - 候选人姓名
  - 录取院校 / 企业
  - 专业 / 岗位
  - 薪资
  - 国家 / 地区
  - QS 排名梯队
  - 名校 / 名企光环
  - 确认截止日期
- 输出为结构化 JSON，便于后续统计和入库。

### 4. 数据清洗与结果展示
- 将解析结果整理为 `pandas DataFrame`。
- 在网页端展示结构化表格，便于人工核对。
- 支持下载 Excel 汇总报表。

### 5. 数据库存储
- 使用 `SQLAlchemy` 将结果写入 PostgreSQL 数据库。
- 默认写入 `offers` 表，便于后续查询和分析。

### 6. 数据可视化分析
- 使用 `Plotly` 展示图表和统计结果。
- 当前页面中包含：
  - Offer 总数统计
  - QS 顶尖院校数量统计
  - 名校 / 名企数量统计
  - 国家 / 地区分布柱状图
  - QS 排名梯队占比分布图

### 7. AI 总结分析
- 基于已解析数据生成简短总结报告。
- 可以从地区分布、院校层次、整体录取情况等角度给出摘要分析。

### 8. 自然语言查询数据库
- 支持通过自然语言提问。
- 系统会将问题转换为 SQL，对 PostgreSQL 中的 `offers` 表进行查询。
- 适合快速统计数量、筛选特定地区/院校/薪资等信息。

## 核心文件说明

项目当前的核心入口文件是：

- `local_app_web.py`：主 Web 应用，包含上传、OCR、LLM 提取、可视化、Excel 导出、数据库写入、Text-to-SQL 查询等核心功能。

其他建议上传的代码与配置文件：

- `requirements.txt`：Python 依赖列表。
- `packages.txt`：系统层依赖说明，适合部署环境参考。
- `app.py`：另一个 Streamlit 版本实现，可作为备份或对比版本保留。
- `local_app.py`：本地版本实现，可作为开发迭代记录保留。
- `batch_ocr.py`：批量 OCR 脚本，可作为离线处理脚本保留。
- `data_clean.py`：数据处理脚本，可作为辅助模块保留。
- `test_ocr.py`、`test_pdf.py`、`test_llm.py`、`test_db.py`：测试或验证脚本，可上传到仓库，但建议后续整理到 `tests/` 目录。
- `.gitignore`：必须上传，用于避免敏感信息和本地文件被提交。
- `README.md`：项目说明文档。

## 不建议上传的内容

以下内容建议不要上传到 GitHub，尤其是公开仓库：

- `.streamlit/secrets.toml`：包含 API Key 等敏感信息。
- `local.txt`：本地临时说明或私有记录。
- `offers/`：样例 Offer 原文件，可能包含隐私信息。
- `ocr_json_results/`：运行过程产生的中间结果。
- `__pycache__/`、`.idea/`、`.venv/`：本地缓存和开发环境文件。
- `Offer汇总报表.xlsx`、测试输出文件、临时图片等生成结果。

## 运行环境要求

### 1. 操作系统
- Windows 10 / 11
- macOS / Linux 理论上也可运行，但需自行适配依赖安装

### 2. Python 环境
- 推荐 Python `3.10`
- 建议使用虚拟环境 `venv` 或 `conda`

### 3. 硬件配置建议
- CPU：Intel i5 / AMD Ryzen 5 及以上
- 内存：至少 8 GB，推荐 16 GB
- 硬盘：至少预留 5 GB 可用空间
- GPU：非必须；无 GPU 也可运行，但 OCR 处理速度会较慢

### 4. 数据库环境
- PostgreSQL `14+` 或兼容版本
- 需要提前创建数据库，例如：`offer_system`

### 5. Python 主要依赖
当前代码中实际涉及的核心依赖包括：

- `streamlit`
- `pymupdf`
- `pandas`
- `openpyxl`
- `paddleocr`
- `openai`
- `sqlalchemy`
- `plotly`
- `langchain-community`
- `langchain-openai`
- `psycopg2-binary`

说明：
- 目前仓库中的 `requirements.txt` 还未完全覆盖上述所有依赖，后续建议补充完善。

### 6. 系统层依赖
参考 `packages.txt`：

- `libgl1`
- `libglib2.0-dev`

如果是在 Linux 或云端部署，这些依赖通常需要提前安装。

### 7. API 与密钥配置
项目运行依赖外部大模型接口，需要在本地创建：

```toml
.streamlit/secrets.toml
```

示例：

```toml
ZHIPU_API_KEY = "your_api_key_here"
```

注意：
- 不要将真实密钥提交到 GitHub。

## 项目启动方式

### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/你的仓库名.git
cd Paddle\ OCR
```

### 2. 创建虚拟环境

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

如果后续补齐依赖，也可以补充安装：

```bash
pip install sqlalchemy plotly langchain-community langchain-openai psycopg2-binary
```

### 4. 配置数据库

- 安装 PostgreSQL
- 创建数据库 `offer_system`
- 根据本机配置修改代码中的数据库连接串

### 5. 配置密钥

在 `.streamlit/secrets.toml` 中写入模型 API Key。

### 6. 启动项目

```bash
streamlit run local_app_web.py
```

## GitHub 上传建议

### 建议作为首版上传的文件

推荐优先上传：

```text
local_app_web.py
requirements.txt
packages.txt
README.md
.gitignore
app.py
local_app.py
batch_ocr.py
data_clean.py
test_ocr.py
test_pdf.py
test_llm.py
test_db.py
```

### 上传前建议先检查

1. 是否包含真实 API Key。
2. 是否包含数据库账号密码。
3. 是否包含真实 Offer、PDF、截图、Excel 等隐私数据。
4. `requirements.txt` 是否足够完整。
5. README 是否说明了项目用途、环境要求、启动方式。

## 后续优化建议

### 1. 完善依赖文件
- 建议补全 `requirements.txt`，确保他人克隆后可直接运行。

### 2. 移除硬编码配置
- 数据库连接地址、用户名、密码建议改为环境变量或 `secrets.toml` 配置。

### 3. 整理项目结构
- 建议后续将测试脚本移动到 `tests/` 目录。
- 建议将不同版本入口文件归档到 `archive/` 或 `legacy/` 目录，保持主仓库结构清晰。

### 4. 增加演示截图
- 建议在 README 中加入系统页面截图、流程图或运行效果图，便于展示项目成果。

### 5. 增加 License
- 如果准备公开仓库，建议补充 `LICENSE` 文件，例如 `MIT License`。

## 目录参考

```text
Paddle OCR/
├─ local_app_web.py
├─ app.py
├─ local_app.py
├─ batch_ocr.py
├─ data_clean.py
├─ requirements.txt
├─ packages.txt
├─ README.md
├─ .gitignore
└─ test_*.py
```

## 说明

本项目当前更适合作为课程项目、作品集项目或原型系统展示版本使用。如果后续准备给他人长期使用，建议继续补充：

- 完整依赖管理
- 配置项外置
- 示例数据脱敏
- 模块化目录结构
- 更规范的测试体系
