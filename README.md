# Paddle OCR Offer Analysis System

一个基于 `Streamlit + PaddleOCR + LLM + PostgreSQL + Langchain` 的 Offer 智能解析项目。专为高校升学指导与企业招聘打造的“本地化、全栈式”智能数据解析与洞察系统。基于机器视觉 (PaddleOCR) 与大语言模型 (LLM)，将杂乱的 Offer 截图/PDF 转化为支撑决策的结构化可视化信息。

系统支持上传图片或 PDF 格式的 Offer 文件，自动完成 OCR 识别、结构化字段提取、结果展示、图表分析、Excel 导出以及自然语言查询数据库，适合作为个人项目展示、数据分析原型系统和求职相关信息管理工具。

## 项目亮点

- 支持图片与 PDF Offer 文件上传
- 基于 PaddleOCR 进行中英文文本识别
- 基于大模型完成结构化字段抽取
- 自动整理为表格并导出 Excel
- 自动写入 PostgreSQL 数据库
- 提供图表化分析结果
- 支持自然语言查询数据库内容

## 功能介绍

### 1. 多文件上传与批量解析
- 支持一次上传多个 Offer 文件
- 支持 `png`、`jpg`、`jpeg`、`pdf` 格式
- PDF 文件可逐页解析

### 2. OCR 文本识别
- 使用 `PaddleOCR` 提取 Offer 图片或 PDF 页面中的文字内容
- 适用于中英文混合场景
- 对扫描件、截图类文件也具备一定适配能力

### 3. 大模型结构化信息提取
系统会将 OCR 文本交给大模型进行语义理解，并抽取关键字段，当前包含：

- 候选人姓名
- 录取机构 / 院校
- 录取专业 / 岗位
- 薪资
- 国家 / 地区
- QS 排名梯队
- 名校 / 名企光环
- 确认截止日期

### 4. 数据展示与导出
- 将解析结果整理为结构化表格
- 支持网页端预览与人工核对
- 支持一键导出 Excel 汇总报表

### 5. 数据库存储
- 使用 `SQLAlchemy` 将解析结果写入 PostgreSQL
- 默认写入 `offers` 表
- 方便进行后续统计分析与数据管理

### 6. 可视化分析
系统支持基于解析结果生成图表，当前包括：

- Offer 总量统计
- QS 顶尖院校数量统计
- 名校 / 名企数量统计
- 国家 / 地区分布图
- QS 排名梯队占比图

### 7. AI 总结分析
- 根据当前解析数据自动生成简洁总结
- 从地区分布、院校层次、整体情况等维度给出摘要分析

### 8. 自然语言查询数据库
- 用户可直接输入自然语言问题
- 系统自动将问题转换为 SQL 并查询 PostgreSQL
- 可用于统计数量、筛选院校、地区、薪资等信息

### Example：
1. 谁的薪资最高？是多少？谁又选择了升学？
2. 谁去了英国留学？院校是什么？
3. 有几个人选择了就业？又有几个人选择了上学？
4. 学生的主要去向在哪些国家？
5. 去英国G5院校的有几人？名字是？

## 技术栈

- Python 3.10
- Streamlit
- PaddleOCR
- PyMuPDF
- OpenAI SDK
- Pandas
- Plotly
- SQLAlchemy
- PostgreSQL
- LangChain

## 运行环境

### 硬件配置建议
- CPU：4 核及以上主流处理器（用于本地 OCR 推理）
- 内存：至少 8 GB，推荐 16 GB
- 硬盘：至少 5 GB 可用空间
- GPU：非必须，无 GPU 也可以运行，若有 NVIDIA 显卡可开启 GPU 加速进一步提升 OCR 速度

### 软件环境
- `>= 3.8` 且 `<= 3.10`（推荐使用 Anaconda 管理虚拟环境）
- `PostgreSQL 12+` (需在本地运行，端口默认 `5432`)
- pip
- 建议使用虚拟环境 `venv` 或 `conda`
- 核心依赖：`PaddlePaddle == 2.6.2`，`PaddleOCR == 2.8.1`

### 系统依赖
如在 Linux 或服务器环境部署，可参考 `packages.txt` 安装系统依赖：

- `libgl1`
- `libglib2.0-dev`

## 安装方式

### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/你的仓库名.git
cd "Paddle OCR"
```

### 2. 创建并激活虚拟环境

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

## 配置说明

项目运行前需要配置大模型 API Key 与数据库连接信息。推荐在项目根目录下创建：

```toml
.streamlit/secrets.toml
```

示例配置如下：

```toml
ZHIPU_API_KEY = "your_api_key_here"
DATABASE_URL = "postgresql+psycopg2://postgres:your_password@localhost:5432/offer_system"
```

如果不使用 `DATABASE_URL`，也可以使用分项配置：

```toml
ZHIPU_API_KEY = "your_api_key_here"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "offer_system"
DB_USER = "postgres"
DB_PASSWORD = "your_password"
```

说明：
- 项目会优先读取 `DATABASE_URL`
- 若未提供 `DATABASE_URL`，会自动读取 `DB_HOST`、`DB_PORT`、`DB_NAME`、`DB_USER`、`DB_PASSWORD`
- 请勿将真实密钥或数据库密码提交到 GitHub

## 数据库准备

启动项目之前，请先完成 PostgreSQL 配置：

1. 安装 PostgreSQL
2. 创建数据库，例如：`offer_system`
3. 确保配置中的用户名、密码、端口可正常连接

## 启动项目

```bash
streamlit run local_app_web.py
```

启动后，在浏览器中打开 Streamlit 页面，即可上传 Offer 文件并进行解析。

## 项目核心文件

- `local_app_web.py`：主 Web 应用入口，包含 OCR、LLM 提取、结果展示、图表分析、Excel 导出、数据库写入与自然语言查询功能
- `requirements.txt`：Python 依赖文件
- `packages.txt`：系统层依赖说明
- `app.py`：备用版本入口
- `batch_ocr.py`：批量 OCR 处理脚本
- `data_clean.py`：辅助数据处理脚本
- `test_ocr.py` / `test_pdf.py` / `test_llm.py` / `test_db.py`：功能验证脚本

## 项目结构

```text
Paddle OCR/
├─ local_app_web.py
├─ app.py
├─ batch_ocr.py
├─ data_clean.py
├─ requirements.txt
├─ packages.txt
├─ README.md
├─ .gitignore
├─ test_ocr.py
├─ test_pdf.py
├─ test_llm.py
└─ test_db.py
```

## 使用说明

1. 启动系统后上传一个或多个 Offer 文件
2. 点击解析按钮，等待 OCR 与大模型处理完成
3. 在页面中查看结构化结果
4. 下载 Excel 汇总文件或继续进行图表分析
5. 使用自然语言输入问题，查询数据库中的 Offer 数据

## 注意事项

- 首次运行 PaddleOCR 时可能会自动下载模型文件
- 如果数据库未正确配置，数据入库和自然语言查询功能将无法使用
- 若上传文件质量较低，OCR 识别结果可能会影响最终提取效果
- 建议在本地或受控环境中使用，避免上传包含敏感隐私信息的真实文件

## License

如需公开发布，建议根据你的使用计划补充相应的开源许可证。
