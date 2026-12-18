"""Read input files and calculate the dashboard's aggregate tables."""
from io import BytesIO

import pandas as pd

REQUIRED = {"AgeM", "AgeF", "IncomeM", "Religion", "DateMth", "Success"}


def read_data(filename, content, sheet=None):
    if filename.lower().endswith('.csv'):
        return [], pd.read_csv(BytesIO(content), keep_default_na=False, na_values=[''])
    with pd.ExcelFile(BytesIO(content)) as book:
        sheets = book.sheet_names
        selected = sheet or ('Data' if 'Data' in sheets else sheets[0])
        return sheets, pd.read_excel(book, sheet_name=selected, keep_default_na=False, na_values=[''])


def normalize(raw):
    df = raw.copy()
    df.columns = df.columns.astype(str).str.strip()
    if not REQUIRED <= set(df.columns):
        return df, 0
    for col in ['AgeM', 'AgeF', 'IncomeM', 'DateMth', 'Success']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    valid = (df[list(REQUIRED)].notna().all(axis=1) & df.Success.isin([0, 1])
             & df.AgeM.between(0, 120) & df.AgeF.between(0, 120)
             & (df.DateMth >= 0) & (df.IncomeM >= 0))
    return df.loc[valid].copy(), int((~valid).sum())


def _rates(df, column):
    out = df.groupby(column, observed=True, dropna=False).Success.agg(Couples='size', rate='mean').reset_index()
    out['Success rate (%)'] = (out.pop('rate') * 100).round(1)
    return out.rename(columns={column: 'Group'})


def in_band(data):
    return (data.AgeM <= 39) & (data.AgeF <= 36)


def income_groups(income):
    # Repeated income values stay in the same group, even when this produces
    # fewer than four groups.
    groups = pd.qcut(income, min(4, len(income)), labels=False, duplicates='drop')
    return ('Group ' + (groups + 1).astype('Int64').astype(str)
            if groups.notna().any() else 'All incomes')


def aggregate(df):
    work = df.copy()
    work['Age band'] = in_band(work).map({True: 'Both in band', False: 'Outside band'})
    work['Dating length'] = pd.cut(work.DateMth, [-1, 6, 12, float('inf')], labels=['0–6', 'Over 6–12', 'Over 12'])
    work['Income group'] = income_groups(work.IncomeM)
    ages = []
    for col, label in [('AgeM', 'Husband'), ('AgeF', 'Wife')]:
        part = work.groupby(col).Success.agg(Couples='size', rate='mean').reset_index().rename(columns={col: 'Age'})
        part['Success rate (%)'] = (part.pop('rate') * 100).round(1)
        part['Partner'] = label
        ages.append(part)
    income = _rates(work, 'Income group')
    bounds = work.groupby('Income group').IncomeM.agg(['min', 'max']).reset_index().rename(columns={'Income group': 'Group', 'min': 'Minimum income', 'max': 'Maximum income'})
    income = income.merge(bounds, on='Group')
    return {'age_band': _rates(work, 'Age band'), 'religion': _rates(work, 'Religion'),
            'dating': _rates(work, 'Dating length'), 'income': income,
            'age': pd.concat(ages, ignore_index=True)}
