# Advanced Retail Sales Dashboard

An interactive data-visualization project for the Data Analyst Internship Task 2.

## Features
- Executive KPI cards
- Interactive date and category filters
- Monthly trend line chart
- Top-category horizontal bar chart
- Contribution donut chart
- Numeric relationship scatter plot (with trendline where possible)
- Distribution histogram and box plot
- Correlation heatmap
- Data-quality summary and duplicate check
- Filtered-data CSV download

## Setup (Windows / VS Code)
1. Extract this ZIP.
2. Put your sales CSV in `Dataset/`. The app can also accept a CSV through its sidebar uploader.
3. Open the extracted folder in VS Code.
4. Open Terminal > New Terminal.
5. Run:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   streamlit run app.py
   ```
6. The dashboard opens in your browser.

## Important
The app detects date, numeric, and categorical fields from the uploaded CSV. Because datasets use different column names and meanings, verify the selected fields in the sidebar before interpreting the charts. If no default CSV is present, upload it using the sidebar.

## Submission
Save dashboard screenshots in `Screenshots/`, and put your written insights and exported PDF report in `Documentation/`. Include the dataset only if its license permits redistribution.
