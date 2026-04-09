import os
import json
import fitz
from paddleocr import PaddleOCR
from openai import OpenAI
import pandas as pd


def get_api_key():
    api_key = os.getenv("ZHIPU_API_KEY")
    if not api_key:
        raise ValueError("Please set the ZHIPU_API_KEY environment variable before running main.py.")
    return api_key


print("Starting OCR engine...")
ocr = PaddleOCR(use_angle_cls=True, lang="ch")

print("Connecting to LLM service...")
client = OpenAI(
    api_key=get_api_key(),
    base_url="https://open.bigmodel.cn/api/paas/v4/"
)

system_prompt = """
【角色】
你是一个极其严谨的 AI 数据提取专家。你的任务是从一段由 OCR 引擎识别出来的、可能带有乱码和错字的杂乱文本中，提取出关键信息并进行数据标准化。

【提取字段要求与标准化规则】
1. "candidate_name"：学生姓名
2. "target_institution"：录取学校或公司
3. "major_or_position"：录取专业或岗位
4. "deadline"：统一转换为 YYYY-MM-DD，没有则填 null

【处理规则】
1. 如果文本中没有明确信息，对应字段填 null。
2. 尽量纠正 OCR 造成的错别字。

【输出格式】
严格输出 JSON 对象，不要附加解释。
"""

folder_path = "offers"
output_folder = "ocr_json_results"
os.makedirs(output_folder, exist_ok=True)
all_offers_data = []

print("Starting batch processing...\n")

for file_name in os.listdir(folder_path):
    file_path = os.path.join(folder_path, file_name)
    file_ext = os.path.splitext(file_name)[1].lower()

    if file_ext not in [".pdf", ".jpg", ".jpeg", ".png", ".bmp"]:
        continue

    print(f"Processing file: {file_name}")
    extracted_texts = []

    if file_ext == ".pdf":
        doc = fitz.open(file_path)
        for page_num in range(doc.page_count):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0))
            temp_img_path = f"temp_{page_num}.png"
            pix.save(temp_img_path)

            result = ocr.ocr(temp_img_path, cls=True)
            if result[0] is not None:
                for line in result[0]:
                    extracted_texts.append(line[1][0])
            os.remove(temp_img_path)
        doc.close()
    else:
        result = ocr.ocr(file_path, cls=True)
        if result[0] is not None:
            for line in result[0]:
                extracted_texts.append(line[1][0])

    ocr_raw_data = "\n".join(extracted_texts)
    if not ocr_raw_data.strip():
        print("No OCR text extracted, skipping.\n")
        continue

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
        final_dict["source_file"] = file_name
        all_offers_data.append(final_dict)
        print("Extraction succeeded.\n")
    except Exception as e:
        print(f"LLM result parsing failed: {e}")

print("Generating Excel report...")

if all_offers_data:
    df = pd.DataFrame(all_offers_data)
    columns_order = ["source_file", "candidate_name", "target_institution", "major_or_position", "deadline"]
    df = df[[col for col in columns_order if col in df.columns]]
    df.rename(columns={
        "candidate_name": "candidate_name",
        "target_institution": "target_institution",
        "major_or_position": "major_or_position",
        "deadline": "deadline",
    }, inplace=True)
    excel_path = "offer_summary.xlsx"
    df.to_excel(excel_path, index=False)
    print(f"Report saved to: {excel_path}")
else:
    print("No valid data extracted. Excel report was not generated.")