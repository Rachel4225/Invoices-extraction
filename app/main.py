import asyncio
from app.extraction import extract_invoices_data
from app.processing import (
    build_invoices_dataframe, generate_financial_summary, create_excel_report
)
from app.config import settings
import os
import json

# async def process_invoices():
#     invoices_filenames, invoices_json = await extract_invoices_data(settings.INVOICES_DIR)
#     invoices_df = build_invoices_dataframe(invoices_filenames, invoices_json)
#     total_s, monthly_df = generate_financial_summary(invoices_df)
#     create_excel_report(invoices_df, total_s, monthly_df, settings.REPORT_FILEPATH)

## 增加保存预测结果部分
async def process_invoices():
    invoices_filenames, invoices_json = await extract_invoices_data(settings.INVOICES_DIR)

    # 新增：保存预测结果
    predictions_dir = os.path.join('output', 'predictions')
    os.makedirs(predictions_dir, exist_ok=True)
    for fname, invoice_json in zip(invoices_filenames, invoices_json):
        base_name, _ = os.path.splitext(fname)  # 去掉 .pdf / .jpg 后缀
        pred_path = os.path.join(predictions_dir, f"{base_name}.json")
        try:
            data = json.loads(invoice_json)  # 将字符串解析为字典
            with open(pred_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to save prediction for {fname}: {e}")

    invoices_df = build_invoices_dataframe(invoices_filenames, invoices_json)
    total_s, monthly_df = generate_financial_summary(invoices_df)
    create_excel_report(invoices_df, total_s, monthly_df, settings.REPORT_FILEPATH)


def main():
    asyncio.run(process_invoices())


if __name__ == '__main__':
    main()