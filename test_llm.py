import json
import os
from pathlib import Path

from openai import OpenAI


def get_api_key():
    api_key = os.getenv("ZHIPU_API_KEY")
    if not api_key:
        raise ValueError("Please set the ZHIPU_API_KEY environment variable before running test_llm.py.")
    return api_key


client = OpenAI(
    api_key=get_api_key(),
    base_url="https://open.bigmodel.cn/api/paas/v4/"
)

system_prompt = """
【角色】
你是一个极其严谨的 AI 数据提取专家。你的任务是从一段由 OCR 引擎识别出来的、可能带有乱码和错字的杂乱文本中，提取出关键信息。

【提取字段要求】
1. "candidate_name" (学生姓名)
2. "target_institution" (录取学校 或 招聘公司名称)
3. "major_or_position" (录取专业 或 岗位名称)
4. "deadline" (提交/确认截止日期，如果没有则填 null)

【处理规则】
1. 如果文本中没有明确包含某一字段，请对应填 null，不要猜测。
2. 克服 OCR 带来的错别字干扰，结合上下文推断最合理的名词。

【输出格式】
严格且仅输出一个合法的 JSON 对象。不要包含 Markdown 标记，不要输出解释性废话。
"""

input_folder = Path("ocr_json_results")

print("Starting LLM extraction test...\n")

if not input_folder.exists():
    raise FileNotFoundError("ocr_json_results directory not found.")

for file_name in os.listdir(input_folder):
    if not file_name.endswith(".json"):
        continue

    file_path = input_folder / file_name
    with open(file_path, "r", encoding="utf-8") as f:
        ocr_raw_data = f.read()

    print(f"Processing: {file_name}")

    response = client.chat.completions.create(
        model="glm-4-flash",
        temperature=0.1,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"这是原始文本，请提取：\n{ocr_raw_data}"}
        ]
    )

    llm_result_str = response.choices[0].message.content.strip()

    try:
        if llm_result_str.startswith("```json"):
            llm_result_str = llm_result_str[7:-3]

        final_dict = json.loads(llm_result_str)
        print("Extraction succeeded:")
        print(f"  candidate_name: {final_dict.get('candidate_name')}")
        print(f"  target_institution: {final_dict.get('target_institution')}")
        print(f"  major_or_position: {final_dict.get('major_or_position')}")
        print(f"  deadline: {final_dict.get('deadline')}")
        print("-" * 50)
    except Exception as e:
        print(f"Extraction failed: {e}")
        print("-" * 50)