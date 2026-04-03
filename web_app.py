import streamlit as st
import csv
import io
from datetime import datetime, timedelta

# --- 1. 計算をする機能 ---
def get_inactive_customers(file_content_str, base_date, years):
    threshold_date = base_date - timedelta(days=365 * years)
    latest_transactions = {}

    reader = csv.DictReader(io.StringIO(file_content_str))
    
    if reader.fieldnames is None or '売上伝票.得意先名' not in reader.fieldnames or '売上伝票日付' not in reader.fieldnames:
        return "HEADER_ERROR"

    for row in reader:
        name = row['売上伝票.得意先名']
        date_str = row['売上伝票日付']
        try:
            date_obj = datetime.strptime(date_str, '%Y/%m/%d')
        except ValueError:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                continue

        if name not in latest_transactions or date_obj > latest_transactions[name]:
            latest_transactions[name] = date_obj

    temp_list = []
    for name, last_date in latest_transactions.items():
        if last_date < threshold_date:
            temp_list.append((name, last_date))

    temp_list.sort(key=lambda x: x[1], reverse=True)

    inactive_customers = []
    for name, last_date in temp_list:
        inactive_customers.append([name, last_date.strftime('%Y/%m/%d')])

    return inactive_customers


# --- 2. 画面のデザインと動き ---
st.title("📦 らくらく仕分けツール (Web版)")
st.write("CSVファイルを読み込んで、指定した期間やり取りのない顧客をリストアップします。")

col1, col2 = st.columns(2)
with col1:
    base_date_input = st.date_input("① 基準となる日付", datetime.now()) 
with col2:
    years = st.number_input("② 何年以上前の人を抽出？", min_value=0.1, value=2.0, step=0.5)

uploaded_file = st.file_uploader("③ 読み込むCSVファイルを選択してください", type=['csv'])

if uploaded_file is not None:
    if st.button("仕分けスタート！", type="primary"):
        
        with st.spinner("データを解析しています..."):
            bytes_data = uploaded_file.getvalue()
            
            # ▼▼▼ 超強化版：文字コード判定と強制突破システム ▼▼▼
            encodings = ['utf-8-sig', 'cp932', 'shift_jis', 'utf-8', 'euc_jp']
            file_content_str = None

            for enc in encodings:
                try:
                    file_content_str = bytes_data.decode(enc)
                    break # 成功したら文字コード探しの旅を終える
                except UnicodeDecodeError:
                    continue
            
            # どの文字コードでもダメだった場合の【最終奥義】
            if file_content_str is None:
                # エラーの原因になる文字だけを「?」に変換して、無理やり読み込ませる
                file_content_str = bytes_data.decode('cp932', errors='replace')
                st.warning("※一部の特殊な文字が読み取れなかったため、「?」に変換して読み込みました。")
            # ▲▲▲ ここまで ▲▲▲

            base_datetime = datetime.combine(base_date_input, datetime.min.time())
            results = get_inactive_customers(file_content_str, base_datetime, years)

            if results == "HEADER_ERROR":
                st.error("エラー：CSVファイルの列名が異なります。「売上伝票日付」「売上伝票.得意先名」が必要です。")
            elif len(results) == 0:
                st.info(f"{years}年以上 取引のない顧客はいませんでした。")
            else:
                st.success(f"仕分け完了！ {years}年以上 取引のない顧客が 【 {len(results)} 名 】 見つかりました。")
                
                st.dataframe(
                    results, 
                    column_config={"0": "顧客の名前", "1": "最終取引日"},
                    hide_index=True,
                    use_container_width=True
                )

                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(['顧客の名前', '最終取引日'])
                writer.writerows(results)
                csv_bytes = output.getvalue().encode('utf-8-sig')

                st.download_button(
                    label="📥 結果をCSVファイルでダウンロード",
                    data=csv_bytes,
                    file_name=f"{years}年以上未取引リスト_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime='text/csv'
                )