import streamlit as st
import os
import json
import fitz  # PyMuPDF
import pandas as pd
from paddleocr import PaddleOCR
from openai import OpenAI
import tempfile
from io import BytesIO
from sqlalchemy import create_engine

# ================= 1. 网页全局配置 =================
st.set_page_config(page_title="Offer 智能解析 (本地满血版)", page_icon="🚀", layout="wide")
st.title("🚀 Offer 智能解析系统 (本地满血版)")
st.markdown("当前运行在 Localhost。已解除所有云端限制，搭载最新版 PaddleOCR 引擎！")


# ================= 2. 加载本地满血引擎 =================
@st.cache_resource
def load_ai_models():
    # 本地算力管够，直接拉起最新版 OCR，不加任何阉割参数！
    ocr_engine = PaddleOCR(use_angle_cls=True, lang="ch")

    # 自动从 .streamlit/secrets.toml 读取秘钥
    llm_client = OpenAI(
        api_key=st.secrets["ZHIPU_API_KEY"],
        base_url="https://open.bigmodel.cn/api/paas/v4/"
    )
    return ocr_engine, llm_client


try:
    ocr, client = load_ai_models()
except Exception as e:
    st.error(f"🚨 引擎启动失败！请检查是否按要求创建了 .streamlit/secrets.toml 文件。详细报错: {e}")
    st.stop()

# 提示词紧箍咒
system_prompt = """
【角色】
你是一个极其严谨的 AI 数据提取专家。你的任务是从一段由 OCR 引擎识别出来的、可能带有乱码和错字的杂乱文本中，提取出关键信息并严格按照要求进行【数据标准化 (Data Normalization)】。

【提取字段要求】
请从文本中提取以下信息，并严格遵循对应字段：
【提取字段要求与标准化规则】
1. "candidate_name" (学生姓名)：保持原样提取。
2. "target_institution" (录取学校/公司)：
   - 【标准化】：如果同时存在中英文，优先统一输出【中文全称】（如：宝洁公司、西交利物浦大学）；
   - 如果是纯海外机构/学院，请输出官方英文全称，并修复 OCR 导致的单词粘连问题（如将 P&GGreater 修复为 P&G Greater）。
3. "major_or_position" (录取专业/岗位)：剔除修饰词，保留核心名词。
4. "deadline" (确认截止日期)：
   - 【硬性标准化】：必须将所有提取到的时间，统一转换为 "YYYY-MM-DD" 的标准格式（例如将 "28 May 2026" 转为 "2026-05-28"；将 "2026年4月15日下午18：00" 转为 "2026-04-15"）。
   - 如果没有明确日期，严格填 null。
5. "salary" (薪资)：提取具体的薪资待遇。如果文本中没有写，严格填 null。
6. "is_top_tier" (是否名校大厂)：请动用你的内置知识库，判断录取机构是否属于【QS世界排名前100】或【世界500强企业】。如果是，输出 true，否则输出 false。

【处理规则】
1. 如果文本中没有明确包含某个字段的信息，请对应的值填 null，绝不允许猜测或捏造。
2. 请克服 OCR 带来的错别字干扰，结合上下文推断最合理的名词/正确的机构名称。

【输出格式】
严格且仅输出一个合法的 JSON 对象。不要包含任何 Markdown 格式（比如 ```json ），不要输出任何解释性或礼貌性的废话。
"""

# ================= 3. 网页 UI 交互逻辑 =================
uploaded_files = st.file_uploader("请选择 Offer 文件 (支持 PDF/图片)", type=["png", "jpg", "jpeg", "pdf"],
                                  accept_multiple_files=True)

if uploaded_files:
    if st.button("⚡ 开始本地极速解析"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        all_offers_data = []
        total_files = len(uploaded_files)

        with tempfile.TemporaryDirectory() as temp_dir:
            for i, uploaded_file in enumerate(uploaded_files):
                file_name = uploaded_file.name
                file_ext = os.path.splitext(file_name)[1].lower()
                status_text.info(f"⏳ 正在处理: {file_name} ({i + 1}/{total_files})...")

                # 存入本地临时目录
                temp_file_path = os.path.join(temp_dir, f"temp_{i}{file_ext}")
                with open(temp_file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                # -------- 步骤 A: OCR 提取文本 --------
                extracted_texts = []
                if file_ext == '.pdf':
                    doc = fitz.open(temp_file_path)
                    for page_num in range(doc.page_count):
                        page = doc[page_num]
                        mat = fitz.Matrix(2.0, 2.0)
                        pix = page.get_pixmap(matrix=mat)
                        temp_img_path = os.path.join(temp_dir, f"page_{page_num}.png")
                        pix.save(temp_img_path)

                        result = ocr.ocr(temp_img_path, cls=True)
                        if result[0] is not None:
                            for line in result[0]:
                                extracted_texts.append(line[1][0])
                    doc.close()
                else:
                    result = ocr.ocr(temp_file_path, cls=True)
                    if result[0] is not None:
                        for line in result[0]:
                            extracted_texts.append(line[1][0])

                ocr_raw_data = "\n".join(extracted_texts)

                # -------- 步骤 B: 呼叫大模型清洗数据 --------
                if ocr_raw_data.strip():
                    try:
                        response = client.chat.completions.create(
                            model="glm-4-flash",
                            temperature=0.1,
                            messages=[
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": f"请提取：\n{ocr_raw_data}"}
                            ]
                        )
                        llm_result_str = response.choices[0].message.content.strip()
                        if llm_result_str.startswith("```json"):
                            llm_result_str = llm_result_str[7:-3]

                        final_dict = json.loads(llm_result_str)
                        final_dict['源文件'] = file_name
                        all_offers_data.append(final_dict)
                    except Exception as e:
                        st.warning(f"⚠️ {file_name} 大模型解析失败: {e}")
                else:
                    st.warning(f"⚠️ {file_name} 未识别到文字。")

                progress_bar.progress((i + 1) / total_files)

        # ================= 4. 数据展示与落库保存 =================
        status_text.success("🎉 全部文件处理完毕！")

        if all_offers_data:
            df = pd.DataFrame(all_offers_data)
            # 加上我们新提取的 'salary' 和 'is_top_tier'
            columns_order = ['源文件', 'candidate_name', 'target_institution', 'major_or_position', 'salary',
                             'is_top_tier', 'deadline']
            df = df[[c for c in columns_order if c in df.columns]]
            df.rename(columns={
                'candidate_name': '候选人姓名',
                'target_institution': '录取机构/公司',
                'major_or_position': '录取专业/岗位',
                'salary': '薪资',  # <--- 新增
                'is_top_tier': '是否QS50或500强',  # <--- 新增 (AI帮你判断好的布尔值)
                'deadline': '确认截止日期'
            }, inplace=True)

            st.subheader("📊 识别结果预览")
            st.dataframe(df, use_container_width=True)

            # --- 🚀 核心新增：自动灌入 PostgreSQL 数据库 ---
            try:
                # 建立数据库连接引擎 (请替换为你的真实密码)
                # 格式: postgresql://用户名:密码@地址:端口/数据库名
                db_password = "123456"
                engine = create_engine(f'postgresql://postgres:123456@localhost:5432/offer_system')

                # Pandas 神级操作：一句话自动建表并写入数据！
                # if_exists='append' 表示如果表存在就追加数据，不存在就自动创建
                # 🚨 把 append 改成 replace，强制刷新表结构！
                df.to_sql('offers', engine, if_exists='replace', index=False)
                st.success("💾 带薪资和名校标签的数据，已全新覆盖写入数据库！")

            except Exception as e:
                st.error(f"❌ 数据库写入失败，请检查密码和数据库名是否正确。报错详情: {e}")

            # --- 保留原有的无痕下载 Excel 功能 ---
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Offer汇总')

            st.download_button(
                label="📥 一键下载 Excel 报表",
                data=output.getvalue(),
                file_name="Offer汇总报表_本地满血版.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

# ================= 5. AI 老板驾驶舱 (LangChain Text-to-SQL) =================
st.markdown("---")
st.subheader("💬 AI 战报中心 (数据对话分析)")
st.info("💡 你可以直接用大白话提问，AI 会自动编写 SQL 帮你查询刚刚入库的 Offer 数据！")

user_question = st.text_input("你想查点什么？",
                              placeholder="例如：帮我统计一下薪水带有'k'的Offer有几个？分别是谁？")

if st.button("🧠 问问数据管家"):
    if user_question:
        with st.spinner("🤖 AI 正在化身 DBA 猛敲 SQL 查数据库..."):
            try:
                from langchain_community.utilities import SQLDatabase
                from langchain_community.agent_toolkits import create_sql_agent
                from langchain_openai import ChatOpenAI

                # 🚨 优化1：【锁死表名】别让它去乱翻数据库，强制只看 offers 表
                db = SQLDatabase.from_uri(
                    "postgresql://postgres:123456@localhost:5432/offer_system",
                    include_tables=["offers"]  # 强行规定它的视野！
                )

                # 2. 召唤大模型
                llm = ChatOpenAI(
                    temperature=0,
                    openai_api_key=st.secrets["ZHIPU_API_KEY"],
                    openai_api_base="https://open.bigmodel.cn/api/paas/v4/",
                    model_name="glm-4-plus"
                )

                # 3. 组装智能体
                agent_executor = create_sql_agent(llm, db=db, agent_type="openai-tools", verbose=True)

                # 🚨 优化2：【业务规范模板】在这个字符串里立下铁规！
                business_rules = """
你是一个精通 PostgreSQL 的高级业务分析师。当前数据库中只有一张名为 offers 的表。
这张表记录了学生收到的 Offer 信息，列名如下：源文件, 候选人姓名, 录取机构/公司, 录取专业/岗位, 薪资, 是否QS50或500强, 确认截止日期。

【执行铁规 - 必须遵守，否则将被惩罚】：
1. 查询的表名必须是 offers（带s），绝对不能写成 offer。
2. 遇到中文列名，生成的 SQL 语句中必须给列名加上双引号！例如：SELECT "候选人姓名", "录取机构/公司" FROM offers。
3. 当用户问“有几个offer”或“总共有多少”时，请使用 SELECT COUNT(*) FROM offers 进行统计。
4. 遇到查不到的数据，请直接告诉我原因，不要回答 I don't know。
5. 请用友好、专业的中文回复用户的最终问题。
6. 绝对不要只告诉我你要用什么 SQL 语句！你必须实际调用工具执行查询，拿到真实的数据库结果！
7. 拿到结果后，必须将其包装成友好的纯中文自然语言直接回答用户。
   - ❌ 严禁出现的回答：“我将使用以下查询...” 或 “To find the person...” 或 “The SQL query is...”
   - ✅ 正确的回答示例：“张三的薪资是 30k。” 或 “表中薪资最高的是李四，月薪为 40k。”
8. 生成的 SQL 语句中，遇到中文列名必须加双引号！例如：SELECT "薪资" FROM offers。

用户的原始问题是：
"""
                # 把我们的铁律和用户的问题绑在一起，强行喂给大模型
                full_prompt = business_rules + user_question

                # 4. 执行带业务规范的查询
                response = agent_executor.invoke({"input": full_prompt})

                st.success("✅ 查询完毕！")
                st.write(response["output"])

            except Exception as e:
                st.error(f"❌ 呀，AI 查库失败了: {e}")
    else:
        st.warning("👆 请先输入你的问题哦！")