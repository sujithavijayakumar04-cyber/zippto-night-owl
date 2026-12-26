# Zippto Night Owl
India AI Open Round 2, Data Analyst (Build).

## Run
1. Put the unzipped competition CSVs in `raw/`.
2. `pip install -r requirements.txt`
3. `python run.py` cleans the data, prints all 12 answers and writes `data/`.
4. `streamlit run app.py` starts the dashboard.

## Files
- `analysis.sql`: cleaning (UTC to IST, test orders, duplicates, city names), refunds, costs
- `queries.sql`: one query per business question
- `app.py`: Streamlit dashboard

## Assumptions
- Refunds take the time of the original order.
- Contribution margin follows `cost_sheet.json`: 22% of (GMV - discount) + delivery fee. Refunds are not deducted.
- Night store cost: ₹2,300 x 16 night-enabled stores x 56 nights (28 Sep to 22 Nov).
