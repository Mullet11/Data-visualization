import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from categories import OTHER_CATEGORY
from dataset import ADULT_SEXES, AGE_GROUPS, AWAKE_ANESTHESIA, CATARACT, KIDNEY_STONE, adults
from formatting import number

FONT = 'Inter, Segoe UI, system-ui, sans-serif'
COLORS = {
    'ink': '#0b0b0b', 'ink_soft': '#52514e', 'muted': '#8a8984', 'grid': '#e8e7e3', 'neutral': '#d6d4cf',
    'male': '#2a78d6', 'female': '#eb6834', 'dark_blue': '#184f95', 'light_blue': '#9ec5f4',
    'unrecorded': '#a8a6a0', 'alert': '#d03b3b', 'track': '#eeede9',
}
SEX_COLORS = {'Pria': COLORS['male'], 'Wanita': COLORS['female']}
UNRECORDED_SEX_LABEL = 'Anak / tidak dicatat'
HIGHLIGHTED_SEX_GAPS = {'Hernia', 'Batu empedu', 'Benjolan / tumor'}
EXCLUDED_FROM_SEX_GAPS = {OTHER_CATEGORY, 'Sesar', 'Kuret'}
CATARACT_AGE_BINS = [0, 39, 49, 59, 69, 79, 120]
CATARACT_AGE_LABELS = ['<40', '40–49', '50–59', '60–69', '70–79', '80+']


def style(fig, height=300, title=None, subtitle=None, legend=False):
    heading = None
    if title:
        heading = f'<b>{title}</b>'
        if subtitle:
            heading += f'<br><span style="font-size:12px;color:{COLORS["ink_soft"]}">{subtitle}</span>'
    fig.update_layout(
        height=height, paper_bgcolor='white', plot_bgcolor='white', separators=',.',
        font=dict(family=FONT, size=12, color=COLORS['ink_soft']), showlegend=legend,
        hoverlabel=dict(font_family=FONT, bgcolor='white'),
        margin=dict(l=6, r=10, t=(58 if subtitle else 36) if title else 8, b=6),
        title=dict(text=heading, x=0.01, xanchor='left', y=0.98, yanchor='top',
                    font=dict(size=15, color=COLORS['ink'])) if heading else None,
        legend=dict(orientation='h', yanchor='bottom', y=1.0, xanchor='right', x=1, title=None),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=COLORS['grid'], tickfont=dict(color=COLORS['ink_soft']))
    fig.update_yaxes(showgrid=False, zeroline=False, tickfont=dict(color=COLORS['ink']))
    return fig


def top_procedures(df, height=330):
    counts = df[df.procedure_category != OTHER_CATEGORY].procedure_category.value_counts().head(10)[::-1]
    if counts.empty:
        return None
    stones = df[df.procedure_category == KIDNEY_STONE]
    stent_removals = int(stones.is_stent_removal.sum())
    other_types = df[~df.procedure_category.isin([OTHER_CATEGORY, KIDNEY_STONE])].procedure_category.value_counts()
    stone_vs_average = len(stones) / other_types.mean() if len(stones) and len(other_types) else None
    categories = list(counts.index)
    is_stone = [category == KIDNEY_STONE for category in categories]
    main_part = [count - stent_removals if stone else count for count, stone in zip(counts.values, is_stone)]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=categories, x=main_part, orientation='h', showlegend=False,
        marker=dict(color=[COLORS['male'] if stone else COLORS['neutral'] for stone in is_stone], cornerradius=4),
        text=[f'operasi batu {value}' if stone else '' for value, stone in zip(main_part, is_stone)],
        textposition='inside', insidetextanchor='middle', textfont=dict(color='white', size=11),
        hovertemplate='%{y}: %{x} operasi<extra></extra>'))
    if KIDNEY_STONE in categories and stent_removals:
        fig.add_trace(go.Bar(
            y=[KIDNEY_STONE], x=[stent_removals], orientation='h', showlegend=False,
            marker=dict(color=COLORS['light_blue'], cornerradius=4), text=[f'lepas selang {stent_removals}'],
            textposition='inside', insidetextanchor='middle', textfont=dict(color=COLORS['dark_blue'], size=11),
            hovertemplate='Hanya melepas selang (DJ stent): %{x} operasi<extra></extra>'))

    def label(count, stone):
        text = f'  {count} ({number(100 * count / len(df))}%)'
        if not stone:
            return text
        note = f'<br>  <span style="font-size:11px">{number(stone_vs_average, 1)}× rata-rata jenis lain</span>'
        return f'<b>{text}</b>' + (note if stone_vs_average else '')

    fig.add_trace(go.Scatter(
        x=list(counts.values), y=categories, mode='text', showlegend=False, hoverinfo='skip',
        text=[label(count, stone) for count, stone in zip(counts.values, is_stone)], textposition='middle right',
        textfont=dict(size=[14 if stone else 11 for stone in is_stone],
                        color=[COLORS['dark_blue'] if stone else COLORS['ink_soft'] for stone in is_stone])))
    fig.update_layout(barmode='stack', bargap=0.28)
    fig.update_xaxes(range=[0, counts.max() * 1.42], showticklabels=False)
    fig.update_yaxes(ticktext=[f'<b>{c}</b>' if stone else c for c, stone in zip(categories, is_stone)],
                        tickvals=categories)
    return style(fig, height, 'Ginjal, "pelanggan" nomor satu kamar operasi',
                    f'Jumlah operasi (dan % dari {number(len(df))} operasi), 10 jenis terbanyak')


def stone_share_by_sex(df, height=270):
    adult = adults(df)
    if adult.empty:
        return None
    fig = make_subplots(rows=1, cols=2, specs=[[{'type': 'domain'}, {'type': 'domain'}]], horizontal_spacing=0.06)
    for column, (sex, color) in enumerate(SEX_COLORS.items(), start=1):
        group = adult[adult.sex == sex]
        center = 0.235 if column == 1 else 0.765
        if group.empty:
            fig.add_trace(go.Pie(values=[1], hole=0.62, marker=dict(colors=[COLORS['track']]), textinfo='none',
                                    hoverinfo='skip', showlegend=False), 1, column)
            fig.add_annotation(x=center, y=0.5, xref='paper', yref='paper', showarrow=False,
                                text=f'{sex}: tidak ada data')
            continue
        counts = group.procedure_category.value_counts()
        stone_count = int(counts.get(KIDNEY_STONE, 0))
        others = counts.drop([KIDNEY_STONE, OTHER_CATEGORY], errors='ignore')
        runner_up = others.index[0] if len(others) else None
        runner_up_count = int(others.iloc[0]) if runner_up else 0
        fig.add_trace(go.Pie(
            values=[stone_count, runner_up_count, len(group) - stone_count - runner_up_count],
            labels=[KIDNEY_STONE, runner_up or '-', OTHER_CATEGORY], hole=0.7, sort=False, direction='clockwise',
            rotation=0, marker=dict(colors=[color, '#bdbbb5', '#e6e4df'], line=dict(color='white', width=2)),
            textinfo='none', showlegend=False,
            hovertemplate='%{label}: %{value} operasi (%{percent})<extra>' + sex + '</extra>'), 1, column)
        fig.add_annotation(
            x=center, y=0.5, xref='paper', yref='paper', xanchor='center', showarrow=False, align='center',
            text=(f'<b style="font-size:20px;color:{color}">{number(100 * stone_count / len(group))}%</b><br>'
                    f'<span style="font-size:11px"><b>{sex.lower()}</b></span>'))
        caption = f'{number(len(group))} operasi'
        if runner_up:
            caption += f'<br>no. 2: {runner_up} {number(100 * runner_up_count / len(group))}%'
        fig.add_annotation(x=center, y=-0.02, xref='paper', yref='paper', xanchor='center', yanchor='top',
                            showarrow=False, font=dict(size=10, color=COLORS['ink_soft']), align='center', text=caption)
    fig = style(fig, height, 'Batu ginjal bukan cuma urusan pria', 'Porsi operasi batu saluran kemih, pasien dewasa')
    fig.update_layout(margin=dict(l=4, r=4, t=58, b=40))
    return fig


def sex_gap_by_procedure(df, height=440, min_patients=None):
    adult = adults(df)
    male_baseline = 100 * (adult.sex == 'Pria').mean() if len(adult) else 50
    adult = adult[~adult.procedure_category.isin(EXCLUDED_FROM_SEX_GAPS)]
    if adult.empty:
        return None
    table = pd.crosstab(adult.procedure_category, adult.sex).reindex(columns=ADULT_SEXES, fill_value=0)
    if min_patients is None:
        min_patients = 30 if len(adult) >= 2000 else 10
    table = table[table.sum(axis=1) >= min_patients]
    if table.empty:
        return None
    table['male_share'] = 100 * table.Pria / (table.Pria + table.Wanita)
    table = table.sort_values('male_share')
    opacity = [1 if category in HIGHLIGHTED_SEX_GAPS else 0.3 for category in table.index]
    labels = [f'<b>{c}</b>' if c in HIGHLIGHTED_SEX_GAPS else c for c in table.index]

    fig = go.Figure()
    for sex, share in [('Pria', -table.male_share), ('Wanita', 100 - table.male_share)]:
        fig.add_trace(go.Bar(
            y=labels, x=share, orientation='h', name=sex, marker=dict(color=SEX_COLORS[sex], opacity=opacity),
            text=[f'{number(abs(value))}% ({count})' for value, count in zip(share, table[sex])],
            textposition='outside', textfont=dict(size=11, color=COLORS['ink']), cliponaxis=False,
            customdata=table[sex], hovertemplate=f'{sex}: %{{customdata}} pasien<extra></extra>'))
    fig.add_vline(x=0, line=dict(color=COLORS['ink'], width=1.2))
    for position, color in [(-male_baseline, COLORS['male']), (100 - male_baseline, COLORS['female'])]:
        fig.add_vline(x=position, line=dict(color=color, width=1.3, dash='dash'))
    for position, text, color in [(-62, '◀ lebih banyak pria', COLORS['male']),
                                    (62, 'lebih banyak wanita ▶', COLORS['female'])]:
        fig.add_annotation(x=position, y=1.0, yref='paper', yanchor='bottom', text=f'<b>{text}</b>', showarrow=False,
                            font=dict(size=12, color=color))
    fig.update_layout(barmode='relative', bargap=0.28)
    fig.update_xaxes(range=[-130, 130], tickvals=[-100, -50, 0, 50, 100], ticktext=['100%', '50%', '0', '50%', '100%'],
                        showgrid=True, gridcolor=COLORS['grid'])
    subtitle = (f'% pasien pria (kiri) dan wanita (kanan), angka dalam kurung = jumlah pasien<br>garis putus-putus = '
                f'rata-rata semua operasi dewasa (pria {number(male_baseline)}%, wanita {number(100 - male_baseline)}%)'
                f' · jenis operasi ≥{min_patients} pasien')
    fig = style(fig, height, 'Hernia milik pria, batu empedu dan benjolan milik wanita', subtitle)
    fig.update_layout(margin=dict(t=96, b=24))
    return fig


def cataract_age_curve(df, height=270):
    cataracts = df[df.procedure_category == CATARACT]
    adult_cataracts = adults(cataracts)
    if adult_cataracts.empty:
        return None
    age_bins = pd.cut(adult_cataracts.age, CATARACT_AGE_BINS, labels=CATARACT_AGE_LABELS)
    table = (pd.crosstab(age_bins, adult_cataracts.sex)
                .reindex(index=CATARACT_AGE_LABELS, columns=ADULT_SEXES).fillna(0))
    fig = go.Figure()
    for sex in ['Wanita', 'Pria']:
        color = SEX_COLORS[sex]
        fig.add_trace(go.Scatter(
            x=CATARACT_AGE_LABELS, y=table[sex], name=sex, mode='lines+markers',
            line=dict(color=color, width=3, shape='spline'),
            marker=dict(size=8, color=color, line=dict(color='white', width=1.5)),
            hovertemplate=f'{sex} %{{x}} tahun: %{{y}} pasien<extra></extra>'))
    male, female = int((adult_cataracts.sex == 'Pria').sum()), int((adult_cataracts.sex == 'Wanita').sum())
    fig.add_annotation(
        x=0.99, y=1.0, xref='paper', yref='paper', xanchor='right', yanchor='top', align='right', showarrow=False,
        text=(f'<b style="font-size:19px;color:{COLORS["male"]}">{male}</b> pria'
                f'<span style="color:{COLORS["muted"]}">  vs  </span>'
                f'<b style="font-size:19px;color:{COLORS["female"]}">{female}</b> wanita'))
    tuesday_share = 100 * (cataracts.weekday == 'Selasa').mean()
    fig.add_annotation(
        x=0.01, y=0.8, xref='paper', yref='paper', xanchor='left', yanchor='top', align='left', showarrow=False,
        text=f'<b style="font-size:15px;color:{COLORS["dark_blue"]}">{number(tuesday_share)}%</b> dioperasi<br>hari Selasa',
        font=dict(size=11, color=COLORS['ink_soft']), bgcolor='#eef4fc', borderpad=4)
    fig.update_yaxes(showgrid=True, gridcolor=COLORS['grid'], rangemode='tozero',
                     range=[0, max(table.values.max(), 1) * 1.35], tickfont=dict(color=COLORS['ink_soft']),
                        title=dict(text='jumlah pasien', font=dict(size=11)))
    fig.update_xaxes(title=dict(text='Usia pasien (tahun)', font=dict(size=11)))
    local_anesthesia = int((cataracts.anesthesia == 'LA').sum())
    return style(fig, height, 'Katarak tidak pilih kasih',
                    f'Jumlah pasien katarak dewasa per kelompok usia · {local_anesthesia} dari {len(cataracts)} bius lokal')


def awake_gauges(df, height=250):
    if df.empty:
        return None
    local_share = 100 * (df.anesthesia == 'LA').mean()
    spinal_share = 100 * (df.anesthesia == 'SAB').mean()
    by_sex = adults(df).groupby('sex').anesthesia.apply(lambda values: 100 * values.isin(AWAKE_ANESTHESIA).mean())

    def gauge(value, color, domain, large):
        return go.Indicator(
            mode='gauge+number', value=value, domain=domain,
            number=dict(suffix='%', valueformat='.1f', font=dict(size=34 if large else 18, color=color, family=FONT)),
            gauge=dict(shape='angular', axis=dict(range=[0, 100], tickvals=[], visible=large),
                        bar=dict(color=color, thickness=0.75), bgcolor=COLORS['track'], borderwidth=0))

    fig = go.Figure()
    fig.add_trace(gauge(local_share + spinal_share, COLORS['dark_blue'], dict(x=[0.02, 0.98], y=[0.42, 1.0]), True))
    for sex, x_range in [('Pria', [0.0, 0.46]), ('Wanita', [0.54, 1.0])]:
        if sex in by_sex.index:
            fig.add_trace(gauge(by_sex[sex], SEX_COLORS[sex], dict(x=x_range, y=[0.0, 0.25]), False))
        fig.add_annotation(x=sum(x_range) / 2, y=0.29, xref='paper', yref='paper', showarrow=False,
                            text=f'<b>{sex}</b>', font=dict(size=12, color=SEX_COLORS[sex]))
    fig.add_annotation(x=0.5, y=0.39, xref='paper', yref='paper', showarrow=False, align='center',
                        text=f'lokal {number(local_share)}% + spinal {number(spinal_share)}%',
                        font=dict(size=11, color=COLORS['ink_soft']))
    fig = style(fig, height)
    fig.update_layout(margin=dict(l=14, r=14, t=10, b=4))
    return fig


def awake_by_age(df, height=120):
    shares = (df.groupby('age_group', observed=True).anesthesia
              .apply(lambda values: 100 * values.isin(AWAKE_ANESTHESIA).mean()).reindex(AGE_GROUPS).dropna())
    if shares.empty:
        return None
    labels = [group.split(' ')[0] for group in shares.index]
    fig = go.Figure(go.Bar(
        y=labels, x=shares.values, orientation='h', marker=dict(color=COLORS['dark_blue'], cornerradius=3),
        text=[f'{number(value)}%' for value in shares.values], textposition='outside', cliponaxis=False,
        textfont=dict(size=11, color=COLORS['ink']), hovertemplate='%{y}: %{x:.1f}% tetap sadar<extra></extra>'))
    fig.update_xaxes(range=[0, 118], showticklabels=False)
    fig.update_yaxes(autorange='reversed')
    fig = style(fig, height)
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4), bargap=0.35)
    return fig


def highlight_quietest_month(fig, df, month_labels):
    counts = df.groupby('month').size()
    if len(counts) < 3:
        return
    month = counts.idxmin()
    change = 100 * (counts[month] - counts.mean()) / counts.mean()
    position = list(counts.index).index(month)
    fig.add_vrect(x0=position - 0.4, x1=position + 0.4, fillcolor=COLORS['alert'], opacity=0.08, line_width=0)
    fig.add_annotation(x=month_labels[month], y=1.0, yref='paper', yanchor='bottom', showarrow=False,
                        text=f'<b>{month_labels[month]}: {number(change)}%</b> dari rata-rata',
                        font=dict(size=11, color=COLORS['alert']))


def monthly_trend_by_sex(df, month_names, height=320):
    month_labels = {index + 1: name[:3] for index, name in enumerate(month_names)}
    sex = df.sex.where(df.sex.isin(ADULT_SEXES), UNRECORDED_SEX_LABEL)
    table = pd.crosstab(df.month, sex)
    fig = go.Figure()
    for group, color in [*SEX_COLORS.items(), (UNRECORDED_SEX_LABEL, COLORS['unrecorded'])]:
        if group not in table:
            continue
        dotted = group == UNRECORDED_SEX_LABEL
        fig.add_trace(go.Scatter(
            x=[month_labels[month] for month in table.index], y=table[group], name=group, mode='lines+markers',
            line=dict(color=color, width=2 if dotted else 3, dash='dot' if dotted else 'solid'),
            hovertemplate=f'{group} %{{x}}: %{{y}} operasi<extra></extra>'))
    fig.update_yaxes(showgrid=True, gridcolor=COLORS['grid'], rangemode='tozero',
                        title=dict(text='operasi per bulan', font=dict(size=11)))
    highlight_quietest_month(fig, df, month_labels)
    return style(fig, height, 'Jumlah operasi per bulan, pria vs wanita', legend=True)


def monthly_trend_by_urgency(df, month_names, height=320):
    month_labels = {index + 1: name[:3] for index, name in enumerate(month_names)}
    table = pd.crosstab(df.month, df.urgency).reindex(columns=['Elektif', 'Cito'], fill_value=0)
    fig = go.Figure()
    for urgency, color in [('Elektif', '#cfcdc7'), ('Cito', COLORS['ink_soft'])]:
        fig.add_trace(go.Scatter(
            x=[month_labels[month] for month in table.index], y=table[urgency], name=urgency, mode='lines',
            stackgroup='urgency', line=dict(color=color, width=1), fillcolor=color,
            hovertemplate=f'{urgency} %{{x}}: %{{y}} operasi<extra></extra>'))
    fig.update_yaxes(showgrid=True, gridcolor=COLORS['grid'], rangemode='tozero',
                        title=dict(text='operasi per bulan', font=dict(size=11)))
    highlight_quietest_month(fig, df, month_labels)
    return style(fig, height, 'Operasi terjadwal (elektif) vs darurat (cito) per bulan', legend=True)
