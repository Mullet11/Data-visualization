import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))

import charts
import insights
from categories import OTHER_CATEGORY
from charts import COLORS
from dataset import ADULT_SEXES, AGE_GROUPS, MONTH_NAMES, available_months, load_data
from formatting import number, signed

ELDERLY, CHILD = AGE_GROUPS[2], AGE_GROUPS[0]
TABLE_COLUMNS = {
    'date': 'Tanggal', 'weekday': 'Hari', 'age': 'Umur', 'age_group': 'Kelompok usia', 'sex': 'Jenis kelamin',
    'procedure_category': 'Jenis penyakit/operasi', 'procedure': 'Tindakan', 'anesthesia': 'Bius',
    'urgency': 'Elektif/Cito',
}
ABOUT_DATA = """
- **Sumber:** Register Pasien Kamar Operasi RS Ansari Saleh, 1 Jan–31 Okt 2026 (3.077 operasi).
- **Jenis kelamin** dari sapaan: TN = pria, NY = wanita. Pasien anak (AN) tidak dicatat jenis kelaminnya, jadi perbandingan pria–wanita hanya untuk pasien dewasa.
- **Jenis penyakit** dikelompokkan dari teks tindakan (src/categories.py).
- **Tetap sadar** = bius lokal (LA) atau spinal (SAB).
- **Rata-rata jenis lain** = rata-rata jumlah operasi 17 jenis lain (tanpa "Lainnya").
- Penyebab (WHY) tiap insight masih dugaan; register tidak mencatatnya.
- Tanpa nama pasien, No. RM, diagnosis, dan nama tenaga medis.
"""


@st.cache_data
def cached_data():
    return load_data()


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def show_chart(fig, empty_message='Tidak ada data untuk filter ini.'):
    if fig is None:
        st.info(empty_message)
        return
    if fig.layout.title.text:
        html(f'<div class="chart-title">{fig.layout.title.text}</div>')
        top_margin = fig.layout.margin.t - 50 if fig.layout.margin.t > 58 else 8
        fig.update_layout(title=None, margin_t=top_margin)
    st.plotly_chart(fig, width='stretch', config={'displayModeBar': False})


def callout(text):
    if text:
        html(f'<div class="callout"><b class="key">Key insight:</b> {text}</div>')


def render_sidebar(df_all, months):
    categories = df_all.procedure_category.value_counts().index
    category_options = [c for c in categories if c != OTHER_CATEGORY] + [OTHER_CATEGORY]
    with st.sidebar:
        st.markdown('## 🏥 Kamar Operasi 2026')
        st.caption('RS Ansari Saleh Banjarmasin · Januari–Oktober 2026')
        month_range = st.select_slider('Rentang bulan', options=months, value=(months[0], months[-1]))
        age_groups = st.multiselect('Kelompok usia', AGE_GROUPS, placeholder='Semua usia')
        procedures = st.multiselect('Jenis penyakit / operasi', category_options, placeholder='Semua jenis')
        urgency = st.radio('Jenis operasi', ['Semua', 'Elektif', 'Cito'], horizontal=True,
                            help='Elektif = terjadwal, Cito = darurat')
        html(f'<div class="legend"><span class="dot" style="background:{COLORS["male"]}"></span>Pria &nbsp; '
                f'<span class="dot" style="background:{COLORS["female"]}"></span>Wanita</div>')
        st.divider()
        st.caption("Muhammad Rakha' Athallah · 2410817310002  \nUAS Visualisasi Data · ULM 2026")
    first_month, last_month = months.index(month_range[0]) + 1, months.index(month_range[1]) + 1
    return {'months': (first_month, last_month), 'age_groups': age_groups, 'procedures': procedures,
            'urgency': urgency}


def apply_filters(df, filters):
    df = df[df.month.between(*filters['months'])]
    if filters['age_groups']:
        df = df[df.age_group.isin(filters['age_groups'])]
    if filters['procedures']:
        df = df[df.procedure_category.isin(filters['procedures'])]
    if filters['urgency'] != 'Semua':
        df = df[df.urgency == filters['urgency']]
    return df


def key_insight_text(s):
    if not s.get('top_two_share') or len(s['ranking']) <= 2:
        return None
    first, second = (name.lower() for name in s['top_two'])
    text = f'<b>{number(s["top_two_share"])}%</b> operasi berasal dari 2 jenis saja: <b>{first}</b> dan <b>{second}</b>.'
    if s['stent_removals']:
        text += f' <b>{number(s["stent_removal_share_of_all"])}%</b> semua operasi hanya untuk melepas selang batu.'
    return text


def attention_text(s):
    quiet = s.get('quiet_month')
    if quiet:
        text = (f'<b>{MONTH_NAMES[quiet["month"] - 1]}</b>: operasi <b>{number(quiet["change"])}%</b> dari rata-rata '
                f'bulanan ({quiet["count"]} vs {number(quiet["average"])})')
        cataracts, stones = s.get('quiet_month_cataracts'), s.get('quiet_month_stones')
        if cataracts and stones and cataracts['change'] is not None and stones['change'] is not None:
            text += f'; katarak <b>{number(cataracts["change"])}%</b>, sedangkan batu hanya {number(stones["change"])}%'
        return text + '.'
    if s.get('stent_removals'):
        return (f'{number(s["stent_removals"])} operasi ({number(s["stent_removal_share_of_stones"])}% operasi batu) '
                f'hanya untuk melepas selang.')
    return None


def render_header(df, is_filtered, s):
    st.title('Siapa yang Masuk Kamar Operasi?')
    html(f'<div class="subtitle">Kamar Operasi RS Ansari Saleh Banjarmasin · Januari–Oktober 2026 · '
            f'<b>{number(len(df))}</b> operasi{" (sesuai filter)" if is_filtered else ""}</div>')
    if df.empty:
        return
    left, right = st.columns(2, gap='small')
    key_text, attention = key_insight_text(s), attention_text(s)
    if key_text:
        left.markdown(f'<div class="banner key">💡 <b>Key insight</b> · {key_text}</div>', unsafe_allow_html=True)
    if attention:
        right.markdown(f'<div class="banner attention">⚠️ <b>Attention</b> · {attention}</div>',
                        unsafe_allow_html=True)
    st.write('')


def render_summary_column(df, s):
    st.markdown('#### Ringkasan')
    stone_detail = f'{number(s["stone_count"])} operasi'
    if s.get('stone_vs_average'):
        stone_detail += f' · {number(s["stone_vs_average"], 1)}× rata-rata jenis lain'
    sex_detail = f'pria {number(s["male_baseline"])}% pasien dewasa' if s.get('male_baseline') is not None else ''
    html(f"""
<div class="kpi"><div class="label">Total operasi</div><div class="value">{number(len(df))}</div>
    <div class="detail">± {number(len(df) / s['month_count'])} operasi per bulan</div></div>
<div class="kpi"><div class="label">Pasien <span class="male">pria</span> / <span class="female">wanita</span></div>
    <div class="value"><span class="male">{number(s['male_count'])}</span> / <span class="female">{number(s['female_count'])}</span></div>
    <div class="detail">{sex_detail} · + {number(s['unrecorded_sex_count'])} anak / tidak dicatat</div></div>
<div class="kpi"><div class="label">Operasi batu saluran kemih</div><div class="value">{number(s['stone_share'])}%</div>
    <div class="detail">{stone_detail}</div></div>
""")
    st.markdown('#### Pasien tetap sadar')
    show_chart(charts.awake_gauges(df))
    html('<div class="note" style="margin:-.6rem 0 .2rem">% operasi tanpa bius total, per kelompok usia</div>')
    show_chart(charts.awake_by_age(df))
    by_age = s.get('awake_by_age', {})
    if ELDERLY in by_age and CHILD in by_age:
        callout(f'Makin tua makin sering sadar: lansia <b>{number(by_age[ELDERLY])}%</b> vs anak {number(by_age[CHILD])}%.')
    elif s.get('awake_share') is not None:
        callout(f'<b>{number(s["awake_share"], 1)}%</b> operasi ({number(s["awake_count"])}) tanpa bius total.')


def stone_callout(df, s):
    if s.get('stone_rank') == 1 and s.get('stone_vs_average'):
        return (f'Batu saluran kemih <b>{number(s["stone_share"])}%</b> operasi, '
                f'<b>{number(s["stone_vs_average"], 1)}×</b> rata-rata jenis lain; '
                f'{number(s["stent_removal_share_of_stones"])}% di antaranya hanya lepas selang '
                f'(± {number(s["stent_removals_per_month"])} per bulan).')
    if len(s['ranking']):
        return f'Terbanyak: <b>{s["ranking"].index[0]}</b> ({number(100 * s["ranking"].iloc[0] / len(df))}% operasi).'
    return None


def stone_by_sex_callout(s):
    male, female = s['Pria'], s['Wanita']
    if s.get('stone_gap') is None or not male['stone_share'] or not female['stone_share']:
        return None
    rank = ''
    if male['stone_rank'] and female['stone_rank']:
        rank = f'; peringkat {male["stone_rank"]} pada pria dan {female["stone_rank"]} pada wanita'
    return (f'Batu <span class="male"><b>{number(male["stone_share"])}%</b></span> operasi pria vs '
            f'<span class="female"><b>{number(female["stone_share"])}%</b></span> wanita: gap hanya '
            f'{number(s["stone_gap"])} poin{rank}.')


def cataract_callout(s):
    cataract = s['cataract']
    if not s.get('cataract_count') or not cataract['male'] + cataract['female']:
        return None
    text = (f'Pria {cataract["male"]} vs wanita {cataract["female"]} '
            f'(<b>{number(cataract["male_share"])}:{number(100 - cataract["male_share"])}</b>)')
    if s.get('cataract_share_of_elderly'):
        text += f'; 1 dari {round(100 / s["cataract_share_of_elderly"])} operasi lansia'
    return (text + f'; <b>{number(s["cataract_tuesday_share"])}%</b> di hari Selasa '
                    f'(semua operasi: {number(s["all_tuesday_share"])}%).')


def sex_gap_callout(s):
    hernia, lump, baseline = s['hernia'], s['lump'], s.get('male_baseline')
    if baseline is None or not hernia['male'] + hernia['female'] or not lump['male'] + lump['female']:
        return None
    lump_female_share = 100 - lump['male_share']
    return (f'Rata-rata pria {number(baseline)}% operasi dewasa, tetapi hernia '
            f'<span class="male"><b>{number(hernia["male_share"])}%</b> pria</span> '
            f'({signed(hernia["male_share"] - baseline)} poin). Benjolan '
            f'<span class="female"><b>{number(lump_female_share)}%</b> wanita</span> '
            f'({signed(lump_female_share - (100 - baseline))} poin dari rata-rata wanita).')


def render_chart_column(df, s):
    show_chart(charts.top_procedures(df))
    callout(stone_callout(df, s))
    left, right = st.columns(2, gap='small')
    with left:
        show_chart(charts.stone_share_by_sex(df), 'Tidak ada pasien dewasa untuk filter ini.')
        callout(stone_by_sex_callout(s))
    with right:
        show_chart(charts.cataract_age_curve(df), 'Tidak ada pasien katarak untuk filter ini.')
        callout(cataract_callout(s))
    show_chart(charts.sex_gap_by_procedure(df), 'Terlalu sedikit pasien dewasa untuk dibandingkan.')
    callout(sex_gap_callout(s))


def ranking_table(s):
    rows = ''
    for rank in range(5):
        cells = []
        for sex in ADULT_SEXES:
            top_five = s[sex]['top_five']
            if rank >= len(top_five):
                cells.append('')
                continue
            name, share = top_five[rank]
            name = f'<b>{name}</b>' if rank == 0 else name
            cells.append(f'{name} <span class="share">{number(share)}%</span>')
        rows += f'<tr><td class="rank">{rank + 1}</td><td>{cells[0]}</td><td>{cells[1]}</td></tr>'
    return (f'<table class="ranking"><tr><th></th><th class="male">Pria</th><th class="female">Wanita</th></tr>'
            f'{rows}</table><div class="note">% dari operasi pasien dewasa tiap jenis kelamin</div>')


def render_side_column(s, overall):
    st.markdown('#### Top 5 operasi')
    html(ranking_table(s))
    st.markdown('#### 5 insight utama')
    cards = ''.join(
        f'<div class="card {card["style"]}"><div class="card-title">{card["title"]}</div>'
        f'<div class="card-value">{card["value"]}</div><div class="card-text">{card["text"]}</div>'
        f'<div class="card-action">→ {card["action"]}</div></div>'
        for card in insights.summary_cards(overall))
    html(cards + '<div class="note">Angka dari seluruh data Jan–Okt (tidak ikut filter). '
                    'Penjelasan lengkap di tab <b>Insight lengkap</b> di bawah.</div>')
    with st.expander('Tentang data'):
        st.markdown(ABOUT_DATA)


def render_full_insights(overall):
    st.caption('Pola WHAT → WHY → SO WHAT → NOW WHAT. Angka dari seluruh data Jan–Okt 2026; WHY adalah dugaan.')
    columns = st.columns(2, gap='medium')
    for index, insight in enumerate(insights.narratives(overall)):
        with columns[index % 2]:
            st.markdown(f'**{insight["title"]}**')
            rows = ''.join(f'<tr><td class="step">{label}</td><td>{insight[key]}</td></tr>'
                            for key, label in [('what', 'WHAT'), ('why', 'WHY'), ('so_what', 'SO WHAT'),
                                                ('now_what', 'NOW WHAT')])
            html(f'<table class="framework">{rows}</table><br>')


def render_trends(df, s, months):
    left, right = st.columns(2)
    with left:
        show_chart(charts.monthly_trend_by_sex(df, months))
    with right:
        show_chart(charts.monthly_trend_by_urgency(df, months))
    quiet = s.get('quiet_month')
    if quiet:
        callout(f'{MONTH_NAMES[quiet["month"] - 1]} adalah bulan paling sepi ({quiet["count"]} operasi, '
                f'{number(quiet["change"])}% dari rata-rata {number(quiet["average"])} per bulan).')


def render_table(df):
    table = df[list(TABLE_COLUMNS)].rename(columns=TABLE_COLUMNS).sort_values('Tanggal')
    table['Tanggal'] = table['Tanggal'].dt.strftime('%d-%m-%Y')
    st.caption(f'{number(len(table))} operasi sesuai filter')
    st.dataframe(table, width='stretch', hide_index=True, height=420)
    st.download_button('Unduh CSV', table.to_csv(index=False).encode('utf-8'), 'register_operasi_2026_filter.csv',
                        'text/csv')


def main():
    st.set_page_config(page_title='Siapa yang Masuk Kamar Operasi? · RS Ansari Saleh 2026', page_icon='🏥',
                        layout='wide', initial_sidebar_state='expanded')
    html(f'<style>{(ROOT / "assets" / "style.css").read_text(encoding="utf-8")}</style>')
    df_all = cached_data()
    months = available_months(df_all)
    df = apply_filters(df_all, render_sidebar(df_all, months))
    overall, filtered = insights.compute(df_all), insights.compute(df)

    render_header(df, len(df) != len(df_all), filtered)
    if df.empty:
        st.warning('Tidak ada operasi untuk kombinasi filter ini.')
        return

    summary, main_charts, side = st.columns((1.5, 4.5, 2), gap='medium')
    with summary:
        render_summary_column(df, filtered)
    with main_charts:
        render_chart_column(df, filtered)
    with side:
        render_side_column(filtered, overall)

    st.divider()
    full_tab, trend_tab, table_tab = st.tabs(['Insight lengkap', 'Tren bulanan', 'Tabel data'])
    with full_tab:
        render_full_insights(overall)
    with trend_tab:
        render_trends(df, filtered, months)
    with table_tab:
        render_table(df)


main()
