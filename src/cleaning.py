import re
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from categories import STENT_REMOVAL_PATTERN, procedure_category, sex_from_title
from dataset import AGE_GROUPS, CLEAN_DATA_PATH, CLEANING_LOG_PATH, KIDNEY_STONE, MONTH_NAMES, WEEKDAY_NAMES

FIRST_DATA_ROW = 6
RAW_COLUMNS = [
    'row_number', 'date', 'patient_name', 'title', 'medical_record_number', 'age', 'diagnosis',
    'procedure', 'anesthesia', 'surgeon', 'specialty', 'anesthesiologist',
    'urgency', 'surgery_class', 'presurgical_assessment', 'surgical_consent', 'site_marking',
    'preanesthesia_assessment', 'anesthesia_consent', 'diagnosis_change', 'safety_checklist', 'intraoperative_monitoring',
    'postoperative_monitoring', 'conversion', 'c_arm', 'assistant_1', 'assistant_2',
    'scrub_nurse', 'circulating_nurse', 'anesthesia_nurse',
]
DOCUMENTS = ['presurgical_assessment', 'surgical_consent', 'site_marking', 'preanesthesia_assessment',
                'anesthesia_consent']
SPECIALTY_ALIASES = {'Tht': 'THT', 'Obsgine': 'Obsgin', 'Obgyn': 'Obsgin'}
VALID_ANESTHESIA = {'SAB', 'LA', 'ETT', 'LMA', 'TIVA', 'BALANCE ANESTESI', 'NASAL KANUL', 'GA', 'SUNGKUP', 'PNB'}
UNRECORDED_ANESTHESIA = 'TIDAK TERCATAT'
LATERALITY_PATTERN = r'\b(?:KANAN|KIRI|OD|OS|ODS|DEXTRA|DEKSTRA|SINISTRA|BILATERAL)\b'
PATIENT_GROUP_BY_TITLE = {'TN': 'Laki-laki dewasa', 'NY': 'Perempuan dewasa', 'AN': 'Anak'}
IDENTIFYING_COLUMNS = ['patient_name', 'medical_record_number', 'diagnosis', 'surgeon', 'anesthesiologist',
                        'assistant_1', 'assistant_2', 'scrub_nurse', 'circulating_nurse', 'anesthesia_nurse']
OUTPUT_COLUMNS = (
    ['id', 'date', 'month', 'month_name', 'period', 'weekday', 'age', 'age_group', 'patient_group', 'sex',
        'procedure', 'procedure_category', 'is_lateral', 'is_stent_removal', 'anesthesia', 'has_anesthesiologist',
        'specialty', 'is_combined_case', 'urgency', 'surgery_class']
    + [f'status_{document}' for document in DOCUMENTS]
    + ['status_safety_checklist', 'documents_complete']
)

log_lines = []


def log(message):
    log_lines.append(message)
    print(message)


def document_status(value):
    if value is None or (isinstance(value, float) and np.isnan(value)) or str(value).strip() == '':
        return 'Kosong'
    text = str(value).strip().upper()
    if set(text) <= {'-'}:
        return 'Tidak berlaku'
    if text in ('LENGKAP', 'ADA'):
        return 'Lengkap'
    if text in ('TIDAK LENGKAP', 'TIDAK ADA'):
        return 'Tidak lengkap'
    return 'Tak dikenal'


def read_workbook(path):
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    records = []
    for sheet in workbook.worksheets:
        sheet_rows = 0
        rows = sheet.iter_rows(min_row=FIRST_DATA_ROW, max_col=len(RAW_COLUMNS), values_only=True)
        for excel_row, values in enumerate(rows, start=FIRST_DATA_ROW):
            if values[0] is None or not re.fullmatch(r'\d+', str(values[0]).strip()):
                continue
            record = dict(zip(RAW_COLUMNS, values))
            record['sheet'], record['excel_row'] = sheet.title, excel_row
            records.append(record)
            sheet_rows += 1
        log(f'  {sheet.title:<16} {sheet_rows:>4} rows' + ('  (skipped: empty)' if sheet_rows == 0 else ''))
    return pd.DataFrame(records)


def drop_exact_duplicates(df):
    key_columns = [column for column in RAW_COLUMNS if column != 'row_number']
    duplicated = df.duplicated(subset=key_columns, keep='first')
    for _, row in df[duplicated].iterrows():
        log(f'  dropped exact duplicate: {row.sheet} row {row.excel_row}')
    log(f'Rows after dropping duplicates: {(~duplicated).sum()}')
    return df[~duplicated].copy()


def add_date_columns(df):
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    log(f'Unreadable dates: {df.date.isna().sum()}')
    df['month'] = df.date.dt.month
    df['month_name'] = df.month.map(lambda month: MONTH_NAMES[month - 1])
    df['weekday'] = df.date.dt.dayofweek.map(dict(enumerate(WEEKDAY_NAMES)))
    df['period'] = np.select([df.month <= 6, df.month <= 8], ['Jan–Jun', 'Jul–Agu'], 'Sep–Okt')
    return df


def clean_specialty(df):
    specialty = df['specialty'].astype(str).str.strip()
    df['is_combined_case'] = specialty.str.contains(r'\+')
    df['specialty'] = specialty.str.split('+').str[0].str.strip().str.title().replace(SPECIALTY_ALIASES)
    log(f'Combined specialty cases (first specialty kept): {df.is_combined_case.sum()}')
    return df


def clean_anesthesia(df):
    anesthesia = df['anesthesia'].astype(str).str.strip().str.upper()
    invalid = ~anesthesia.isin(VALID_ANESTHESIA)
    log(f'Invalid anesthesia -> "{UNRECORDED_ANESTHESIA}": {invalid.sum()} {anesthesia[invalid].value_counts().to_dict()}')
    df['anesthesia'] = anesthesia.where(~invalid, UNRECORDED_ANESTHESIA)
    df['has_anesthesiologist'] = df['anesthesiologist'].astype(str).str.strip().str.lower().str.startswith('dr')
    return df


def clean_surgery_type(df):
    urgency = df['urgency'].astype(str).str.strip().str.upper()
    df['urgency'] = urgency.replace({'ELEKTIF': 'Elektif', 'CITO': 'Cito'})
    df['surgery_class'] = df['surgery_class'].astype(str).str.strip().replace({'None': np.nan, '': np.nan})
    return df


def clean_age(df):
    age = pd.to_numeric(df['age'].astype(str).str.replace(',', '').str.strip(), errors='coerce')
    out_of_range = (age < 0) | (age > 120)
    log(f'Missing or unreadable age: {age.isna().sum()}, outside 0–120 set to missing: {out_of_range.sum()}')
    df['age'] = age.where(~out_of_range)
    df['age_group'] = pd.cut(df.age, [-1, 17, 59, 200], labels=AGE_GROUPS)
    return df


def add_patient_columns(df):
    title = df['title'].astype(str).str.strip().str.upper()
    df['sex'] = title.map(sex_from_title)
    df['patient_group'] = title.map(PATIENT_GROUP_BY_TITLE).fillna('Tidak diketahui')
    return df


def add_procedure_columns(df):
    procedure = df['procedure'].astype(str).str.strip().str.upper().str.replace(r'\s+', ' ', regex=True)
    df['procedure'] = procedure
    df['is_lateral'] = procedure.str.contains(LATERALITY_PATTERN)
    df['procedure_category'] = procedure.map(procedure_category)
    df['is_stent_removal'] = (df.procedure_category == KIDNEY_STONE) & procedure.str.contains(STENT_REMOVAL_PATTERN)
    log(f'Procedure categories: {df.procedure_category.value_counts().to_dict()}')
    return df


def add_document_status(df):
    for document in DOCUMENTS + ['safety_checklist']:
        df[f'status_{document}'] = df[document].map(document_status)
        log(f'  {document:<25} {df[f"status_{document}"].value_counts().to_dict()}')
    status_columns = [f'status_{document}' for document in DOCUMENTS]
    df['documents_complete'] = df[status_columns].isin(['Lengkap', 'Tidak berlaku']).all(axis=1)
    return df


def anonymize(df):
    df = df.sort_values(['date', 'sheet', 'excel_row']).reset_index(drop=True)
    df.insert(0, 'id', [f'OP{index + 1:04d}' for index in range(len(df))])
    log(f'Dropped identifying columns: {", ".join(IDENTIFYING_COLUMNS)}')
    return df[OUTPUT_COLUMNS]


def clean(df):
    log(f'Rows read: {len(df)}')
    steps = [drop_exact_duplicates, add_date_columns, clean_specialty, clean_anesthesia, clean_surgery_type,
                clean_age, add_patient_columns, add_procedure_columns, add_document_status, anonymize]
    for step in steps:
        df = step(df)
    return df


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage: python src/cleaning.py "<path to REGISTER 2026 PASIEN.xlsx>"')
    source = Path(sys.argv[1])
    log(f'Source: {source.name}')
    df = clean(read_workbook(source))
    CLEAN_DATA_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(CLEAN_DATA_PATH, index=False, date_format='%Y-%m-%d')
    log(f'Result: {len(df)} surgeries, {df.date.min():%d %b %Y} to {df.date.max():%d %b %Y}, {df.shape[1]} columns')
    CLEANING_LOG_PATH.write_text('\n'.join(log_lines), encoding='utf-8')


if __name__ == '__main__':
    main()
