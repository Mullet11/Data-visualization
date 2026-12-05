from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / 'data'
CLEAN_DATA_PATH = DATA_DIR / 'surgery_register_2026_clean.csv'
CLEANING_LOG_PATH = DATA_DIR / 'cleaning_log.txt'

MONTH_NAMES = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober',
                'November', 'Desember']
WEEKDAY_NAMES = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
AGE_GROUPS = ['Anak (0–17)', 'Dewasa (18–59)', 'Lansia (60+)']
ADULT_SEXES = ['Pria', 'Wanita']
KIDNEY_STONE = 'Batu saluran kemih'
CATARACT = 'Katarak'
AWAKE_ANESTHESIA = ['LA', 'SAB']


def load_data(path=CLEAN_DATA_PATH):
    return pd.read_csv(path, parse_dates=['date'])


def adults(df):
    return df[df.sex.isin(ADULT_SEXES)]


def available_months(df):
    return MONTH_NAMES[:int(df.month.max())]
