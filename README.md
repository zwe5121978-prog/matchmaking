# Matchmaking dashboard

A Streamlit decision-support dashboard inspired by the project in `matchmaking-main`. It opens the included synthetic course workbook by default, and accepts CSV, XLSX, and XLS uploads.

## Streamlit Community Cloud

Deploy the GitHub repository with `app.py` as the entry point and Python 3.12. Keep `.streamlit/config.toml` and `matchmaking-main/data/Marriage_Data.xlsx` in their existing folders.

For AI answers, open **Advanced settings → Secrets** in Streamlit and set the top-level secret `OPENAI_API_KEY` there. Anyone with app access can submit questions that use this key. The app can also run without a key using prepared answers.

## Run locally

```bash
python3 -m pip install -r requirements.txt
streamlit run app.py
```

Open **Data** in the top bar to upload a file, select a worksheet or change AI interpretation settings. Use the religion and dating filters under the question box. **Ask agent** offers suggested questions that use those filters.

The dashboard uses these columns from the reference workbook.

- `AgeM` and `AgeF` — husband and wife ages
- `IncomeM` — husband's income
- `Religion` — religion category
- `DateMth` — months dating
- `Success` — outcome coded 0 or 1

Rows with missing or invalid required values are excluded from the matching analyses and counted in a warning. Other datasets can still be uploaded and previewed with a missing-value summary. Filters apply to the dashboard and question results. Income groups use up to four quantiles, keeping equal incomes together.

The age band comes from the reference project and means husband aged 39 or under and wife aged 36 or under. Outcomes describe the uploaded data and do not establish cause. The included course data is synthetic and records couples who married.

Each supported question shows a summary, an interactive chart, the supporting rows and the SQL that produced them. The app creates an in-memory SQLite table called `filtered_couples` from the valid rows in the current selection. Income queries include an `IncomeGroup` column calculated from that selection.

AI interpretation starts on when `OPENAI_API_KEY` is set in the environment or a local `.env` file. An AI answer uses two OpenAI requests. First the model selects a grouping and measure from the available analyses. The app runs the corresponding read-only query locally, then sends the question, SQL and result rows for a short summary. Small groups may reveal individual values. `OPENAI_MODEL` optionally selects a model, defaulting to `gpt-4.1-mini`.

Turn off **Data → AI interpretation** to use prepared tables for age, religion, dating and income. The app uses these tables automatically when no key is configured.
