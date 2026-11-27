# Workora Interactive Business Intelligence Dashboard

This project contains a Streamlit + Plotly dashboard built from the four supplied CSV datasets.

## Run locally
1. Install Python 3.10 or newer.
2. Extract this ZIP.
3. Open a terminal in the extracted `Workora_Interactive_Dashboard` folder.
4. Run:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
5. Streamlit will open the dashboard in your browser (usually http://localhost:8501).

## Publish a public dashboard (Streamlit Community Cloud)
1. Create/sign in to a GitHub account.
2. Create a new public repository, for example `workora-interactive-dashboard`.
3. Upload all files in this folder (app.py, requirements.txt, and the four CSV files).
4. Visit https://share.streamlit.io/ and connect GitHub.
5. Select the repository, branch `main`, and main file path `app.py`.
6. Click Deploy. After deployment, copy the public app URL for submission.

## Dashboard contents
- KPI cards: Total Revenue, Active Customers, Churn Rate, Average Ticket Size, Registration Rate.
- Filters: Date range, Region, and category dimension/value.
- Tabs: Acquisition & Engagement, Checkout & A/B Test, Customer Retention, Regional Intelligence.
- Interactive Plotly charts and a regional scatter map.

## Data cleaning and assumptions
- All records are synthetic learning data, not actual Workora business results.
- `customer_churn.csv` has 605 rows but 600 unique CustomerIDs. Duplicate CustomerIDs are removed, keeping the first record (5 records removed).
- Missing customer Region values (13) are labelled `Unknown`.
- `TotalChargesINR` contains non-numeric `unknown` values; these are converted to missing and filled with the median of valid values.
- Outliers are retained and not capped or removed.
- No cross-file joins are performed because no shared, verified join key exists across the four data files.
- Date filters apply to website traffic and checkout only. Customer churn and regional data have no date field.
- Region filters use each dataset's native field (traffic Region, customer Region, regional State); these labels are not assumed to be equivalent across files.
- Category filter applies to one selected category dimension at a time.
- Total Revenue = sum of checkout `OrderValueINR`; Average Ticket Size = revenue / converted visitors.
- Active Customers = cleaned customer records with `Churn = No`; Churn Rate = `Churn = Yes` / cleaned customer records.
- Registration Rate = registered sessions / filtered website sessions.
- A/B test comparisons are descriptive; no statistical significance claim is made.
