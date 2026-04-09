import streamlit as st
import os
import json
import fitz  # PyMuPDF
import pandas as pd
from paddleocr import PaddleOCR
from openai import OpenAI
import tempfile
from io import BytesIO
from urllib.parse import quote_plus
from sqlalchemy import create_engine
import plotly.express as px  # 画图

# ================= 1. 网页全局配置 =================
st.set_page_config(page_title="Offer 智能解析 (本地)", page_icon="🚀", layout="wide")

# 🧠 【新增】：初始化记忆芯片。这行代码保证了你的报表和图表再也不会神秘消失！
if 'parsed_df' not in st.session_state:
    st.session_state.parsed_df = None

st.title("🚀 Offer 智能解析系统 (本地)")
st.markdown("当前运行在 Localhost。已解除所有云端限制，搭载最新版 PaddleOCR 引擎！")


# ================= 2. 加载本地满血引擎 =================
def get_config_value(name, default=None):
    env_value = os.getenv(name)
    if env_value not in (None, ""):
        return env_value

    try:
        if name in st.secrets:
            secret_value = st.secrets[name]
            if secret_value not in (None, ""):
                return secret_value
    except Exception:
        pass

    return default


def get_database_url():
    database_url = get_config_value("DATABASE_URL")
    if database_url:
        return database_url

    db_host = get_config_value("DB_HOST", "localhost")
    db_port = get_config_value("DB_PORT", "5432")
    db_name = get_config_value("DB_NAME", "offer_system")
    db_user = get_config_value("DB_USER", "postgres")
    db_password = get_config_value("DB_PASSWORD", "")

    auth = db_user
    if db_password:
        auth = f"{db_user}:{quote_plus(str(db_password))}"

    return f"postgresql+psycopg2://{auth}@{db_host}:{db_port}/{db_name}"

@st.cache_resource
def load_ai_models():
    ocr_engine = PaddleOCR(use_angle_cls=True, lang="ch")
    llm_client = OpenAI(
        api_key=get_config_value("ZHIPU_API_KEY"),
        base_url="https://open.bigmodel.cn/api/paas/v4/"
    )
    return ocr_engine, llm_client

try:
    ocr, client = load_ai_models()
except Exception as e:
    st.error(f"🚨 引擎启动失败！请检查是否按要求创建了 .streamlit/secrets.toml 文件。详细报错: {e}")
    st.stop()

# 提示词约束
system_prompt = """
【角色】
你是一个极其严谨的 AI 数据提取专家。你的任务是从一段由 OCR 引擎识别出来的杂乱文本中，提取出关键信息并进行数据标准化。

【提取字段要求与标准化规则】
1. "candidate_name" (学生姓名)：保持原样提取。
2. "target_institution" (录取学校/公司)：优先中文全称，纯海外修复单词粘连。
3. "major_or_position" (录取专业/岗位)：剔除修饰词，保留核心名词。
4. "deadline" (确认截止日期)：必须统一转换为 "YYYY-MM-DD" 格式。没有则填 null。
5. "salary" (薪资)：提取具体的薪资待遇。如果不是企业录取而是高校升学，严格填 null。
6. "region" (学校/企业地区)：结合机构名称，输出其所在的国家或地区（例如：美国、英国、中国香港、新加坡、中国大陆等）。
7. "qs_tier" (QS排名梯队)：判断该院校的QS世界排名，将其归类为以下四个梯队之一输出："QS前50", "QS 51-100", "QS 101-200", "200名以后"。如果录取的是企业，请填 "企业/非高校"。
8. "elite_title" (名校/名企光环)：
   - 如果是美国常春藤盟校，严格输出 "常春藤"
   - 如果是英国G5超级精英大学，严格输出 "英国G5"
   - 如果是澳洲八大，严格输出 "澳洲八大"
   - 如果是香港前三，严格输出“港前三”
   - 如果是世界500强企业，严格输出 "世界500强"
   - 如果都不属于，严格输出 "无"
   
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

                temp_file_path = os.path.join(temp_dir, f"temp_{i}{file_ext}")
                with open(temp_file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

                # -------- 步骤 A: OCR --------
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

                # -------- 步骤 B: 大模型 --------
                if ocr_raw_data.strip():
                    try:
                        response = client.chat.completions.create(
                            model="glm-4-plus",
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

            # -------- 步骤 C: 数据清洗落库与保存记忆 --------
            status_text.success("🎉 全部文件处理完毕！")
            if all_offers_data:
                df = pd.DataFrame(all_offers_data)

                # 🚨 加入我们新定义的三个字段
                columns_order = ['源文件', 'candidate_name', 'target_institution', 'major_or_position', 'salary',
                                 'region', 'qs_tier', 'elite_title', 'deadline']
                df = df[[c for c in columns_order if c in df.columns]]

                # 🚨 映射为优美的中文表头
                df.rename(columns={
                    'candidate_name': '候选人姓名',
                    'target_institution': '录取机构/院校',
                    'major_or_position': '录取专业/岗位',
                    'salary': '薪资',
                    'region': '国家/地区',
                    'qs_tier': 'QS排名梯队',
                    'elite_title': '名校/名企光环',
                    'deadline': '确认截止日期'
                }, inplace=True)

                try:
                    engine = create_engine(get_database_url())
                    # 因为用了 replace，数据库会自动把旧表拆掉，根据新表头建新表！
                    df.to_sql('offers', engine, if_exists='replace', index=False)
                    st.success("💾 包含高校地区、QS梯队、藤校G5标签的数据已全新覆盖写入数据库！")
                    st.session_state.parsed_df = df
                except Exception as e:
                    st.error(f"❌ 数据库写入失败: {e}")

# ================= 4. 高级仪表盘与数据展示 =================
# 🚨 这里的代码独立于上面的按钮，只要保险箱有数据，永远显示！
if st.session_state.parsed_df is not None:
    df = st.session_state.parsed_df
    st.markdown("---")

    # 使用 Tabs 分离枯燥数据和炫酷图表
    tab1, tab2 = st.tabs(["📊 原始数据核对", "🏆 可视化图表"])

    with tab1:
        st.dataframe(df, use_container_width=True)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Offer汇总')
        st.download_button("📥 一键下载 Excel 报表", data=output.getvalue(), file_name="Offer汇总_带图表版.xlsx")

    with tab2:
        st.subheader("🎓 全球升学与就业宏观分析")
        col1, col2, col3 = st.columns(3)
        total_offers = len(df)

        # 统计 QS前50 或 带有光环的数量
        top_qs_count = df[df['QS排名梯队'] == 'QS前50'].shape[0] if 'QS排名梯队' in df.columns else 0
        elite_count = df[(df['名校/名企光环'] != '无') & (df['名校/名企光环'].notna())].shape[
            0] if '名校/名企光环' in df.columns else 0

        col1.metric("总计收到 Offer", f"{total_offers} 份")
        col2.metric("QS前50 院校", f"{top_qs_count} 份")
        col3.metric("获 藤校/G5/名企 光环", f"{elite_count} 份")

        # 动态可视化图表
        col_chart1, col_chart2 = st.columns(2)
        with col_chart1:
            # 图表 1：国家/地区分布（看去哪个国家留学的人最多）
            if '国家/地区' in df.columns:
                region_counts = df['国家/地区'].value_counts().reset_index()
                region_counts.columns = ['国家/地区', '数量']
                fig_bar = px.bar(region_counts, x='国家/地区', y='数量', title="全球国家/地区 Offer 分布", text='数量',
                                 template="plotly_white", color='国家/地区')
                st.plotly_chart(fig_bar, use_container_width=True)

        with col_chart2:
            # 图表 2：QS 梯队分布饼图
            if 'QS排名梯队' in df.columns:
                qs_counts = df['QS排名梯队'].value_counts().reset_index()
                qs_counts.columns = ['QS排名梯队', '数量']
                fig_pie = px.pie(qs_counts, names='QS排名梯队', values='数量', title="院校 QS 排名梯队占比", hole=0.4)
                st.plotly_chart(fig_pie, use_container_width=True)

        # 🤖 AI 智能总结一键生成 (已适配新版升学逻辑)
        st.markdown("---")
        if st.button("✨ 一键生成 AI 深度洞察报告 (Summary)"):
            with st.spinner("🤖 AI 正在纵览全局升学与就业数据，奋笔疾书..."):
                try:
                    # 🚨 修正点：这里的列名必须和上面 df.rename 后的中文名完全一致
                    selected_cols = ['候选人姓名', '录取机构/院校', '国家/地区', 'QS排名梯队', '名校/名企光环']
                    # 过滤掉不存在的列（防御性编程）
                    available_cols = [c for c in selected_cols if c in df.columns]
                    data_str = df[available_cols].to_dict(orient='records')

                    summary_prompt = f"""
                    你是资深升学指导专家与人力资源总监。请根据以下录取的详细数据，写一段 200 字以内的深度分析总结。

                    要求：
                    1. 分析地域分布趋势（比如主要集中在哪些国家/地区）。
                    2. 分析院校层次（有多少比例进入了 QS 前 50，是否有藤校或 G5 等名校光环）。
                    3. 给出整体评价，字数干练，排版清晰。

                    数据如下：\n{data_str}
                    """

                    res = client.chat.completions.create(
                        model="glm-4-flash",  # 这里可以用 flash 快速生成
                        messages=[{"role": "user", "content": summary_prompt}],
                        temperature=0.3
                    )
                    st.success("✅ AI 战报已生成：")
                    st.info(res.choices[0].message.content)
                except Exception as e:
                    st.error(f"生成失败，请检查数据格式。报错详情：{e}")

# ================= 5. AI 数据查询 (LangChain Text-to-SQL) =================
st.markdown("---")
st.subheader("💬 AI 数据查询（Text2SQL）")
st.info("💡 你可以直接用大白话提问，AI 会自动编写 SQL 帮你查询数据库！")

user_question = st.text_input("你想查点什么？", placeholder="例如：帮我统计一下薪水带有'k'的Offer有几个？分别是谁？")

if st.button("🧠 问问数据管家"):
    if user_question:
        with st.spinner("🤖 AI 正在化身 DBA 猛敲 SQL 查数据库..."):
            try:
                from langchain_community.utilities import SQLDatabase
                from langchain_community.agent_toolkits import create_sql_agent
                from langchain_openai import ChatOpenAI

                db = SQLDatabase.from_uri(get_database_url(),
                                          include_tables=["offers"])
                llm = ChatOpenAI(temperature=0,
                                 api_key=get_config_value("ZHIPU_API_KEY"),
                                 base_url="https://open.bigmodel.cn/api/paas/v4/",
                                 model="glm-4-plus")

                business_rules = """
你是一个精通 PostgreSQL 的高级业务分析师。当前数据库中只有一张名为 offers 的表。
列名如下：源文件, 候选人姓名, 录取机构/院校, 录取专业/岗位, 薪资, 国家/地区, QS排名梯队, 名校/名企光环, 确认截止日期。

【执行铁规 - 必须遵守，否则将被惩罚】：
1. 查询的表名必须是 offers（带s），绝对不能写成 offer。
2. 遇到中文列名，生成的 SQL 语句中必须给列名加上双引号！例如：SELECT "候选人姓名", "录取机构/公司" FROM offers，或：SELECT "名校/名企光环" FROM offers。
3. 当用户问“有几个offer”或“总共有多少”时，请使用 SELECT COUNT(*) FROM offers 进行统计。
4. 遇到查不到的数据，请直接告诉我原因，不要回答 I don't know。
5. 请用友好、专业的中文回复用户的最终问题。
6. 绝对不要只告诉我你要用什么 SQL 语句！你必须实际调用工具执行查询，拿到真实的数据库结果！
7. 拿到结果后，必须将其包装成友好的纯中文自然语言直接回答用户。
   - ❌ 严禁出现的回答：“我将使用以下查询...” 或 “To find the person...” 或 “The SQL query is...”
   - ✅ 正确的回答示例：“张三的薪资是 30k。” 或 “表中薪资最高的是李四，月薪为 40k。”
8. 生成的 SQL 语句中，遇到中文列名必须加双引号！例如：SELECT "薪资" FROM offers。
9. 如果用户问关于“地区”或“哪国”的问题，请查询 "国家/地区" 列。
10. 如果用户问关于“藤校”或“G5”的问题，请查询 "名校/名企光环" 列。

用户的原始问题是："""

                agent_executor = create_sql_agent(llm, db=db, agent_type="openai-tools", verbose=False)
                response = agent_executor.invoke({"input": business_rules + user_question})

                st.success("✅ 查询完毕！")
                st.write(response["output"])
            except Exception as e:
                st.error(f"❌ 呀，AI 查库失败了: {e}")
    else:
        st.warning("👆 请先输入你的问题哦！")

