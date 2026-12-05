from categories import OTHER_CATEGORY
from dataset import (ADULT_SEXES, AGE_GROUPS, AWAKE_ANESTHESIA, CATARACT, KIDNEY_STONE, MONTH_NAMES, adults,
                        load_data)
from formatting import number, signed

PRODUCTIVE_AGE = 'Dewasa (18–59)'
ELDERLY = 'Lansia (60+)'
CHILD = 'Anak (0–17)'


def percent(part, whole):
    return 100 * part / whole if whole else None


def change_from_average(counts, month):
    if counts.mean() == 0:
        return None
    count = int(counts.get(month, 0))
    return {'count': count, 'average': counts.mean(), 'change': percent(count - counts.mean(), counts.mean())}


def quietest_month(df):
    counts = df.groupby('month').size()
    if len(counts) < 3:
        return None
    month = int(counts.idxmin())
    return {'month': month, **change_from_average(counts, month)}


def monthly_counts(subset, months):
    return subset.groupby('month').size().reindex(months, fill_value=0)


def contribution_stats(df):
    total = len(df)
    category = df.procedure_category
    ranking = category[category != OTHER_CATEGORY].value_counts()
    stones = df[category == KIDNEY_STONE]
    other_types = ranking.drop(KIDNEY_STONE, errors='ignore')
    stent_removals = int(stones.is_stent_removal.sum())
    return {
        'ranking': ranking,
        'top_two': list(ranking.index[:2]),
        'top_two_share': percent(ranking.iloc[:2].sum(), total) if len(ranking) >= 2 else None,
        'stone_count': len(stones),
        'stone_share': percent(len(stones), total),
        'stone_vs_average': len(stones) / other_types.mean() if len(stones) and len(other_types) else None,
        'stone_rank': list(ranking.index).index(KIDNEY_STONE) + 1 if KIDNEY_STONE in ranking.index else None,
        'stent_removals': stent_removals,
        'stent_removal_share_of_stones': percent(stent_removals, len(stones)),
        'stent_removal_share_of_all': percent(stent_removals, total),
        'stent_removals_per_month': stent_removals / df.month.nunique(),
        'stone_productive_share': percent((stones.age_group == PRODUCTIVE_AGE).sum(), len(stones)),
        'all_productive_share': percent((df.age_group == PRODUCTIVE_AGE).sum(), total),
    }


def quiet_month_stats(df):
    quiet = quietest_month(df)
    if not quiet:
        return {'quiet_month': None}
    months = sorted(df.month.unique())
    month = quiet['month']
    stones = df[df.procedure_category == KIDNEY_STONE]
    cataracts = df[df.procedure_category == CATARACT]
    in_quiet_month = df.month == month
    return {
        'quiet_month': quiet,
        'quiet_month_stones': change_from_average(monthly_counts(stones, months), month) if len(stones) else None,
        'quiet_month_stone_share': percent((in_quiet_month & (df.procedure_category == KIDNEY_STONE)).sum(),
                                            in_quiet_month.sum()),
        'quiet_month_cataracts': change_from_average(monthly_counts(cataracts, months), month) if len(cataracts) else None,
        'next_month_cataracts': (change_from_average(monthly_counts(cataracts, months), month + 1)
                                    if len(cataracts) and month + 1 in months else None),
    }


def sex_stats(df):
    adult = adults(df)
    stats = {'adult_count': len(adult)}
    for sex in ADULT_SEXES:
        group = adult[adult.sex == sex]
        counts = group.procedure_category.value_counts()
        named = counts.drop(OTHER_CATEGORY, errors='ignore')
        stones = group[group.procedure_category == KIDNEY_STONE]
        stats[sex] = {
            'count': len(group),
            'stone_share': percent(counts.get(KIDNEY_STONE, 0), len(group)),
            'stone_rank': list(named.index).index(KIDNEY_STONE) + 1 if KIDNEY_STONE in named.index else None,
            'top_five': [(name, percent(count, len(group))) for name, count in named.head(5).items()],
            'stone_median_age': stones.age.median() if len(stones) else None,
            'stone_stent_removal_share': percent(stones.is_stent_removal.sum(), len(stones)),
            'cataract_share': percent(counts.get(CATARACT, 0), len(group)),
            'caesarean_share': percent(counts.get('Sesar', 0), len(group)),
        }
    both = stats['Pria']['count'] and stats['Wanita']['count']
    stats['stone_gap'] = stats['Pria']['stone_share'] - stats['Wanita']['stone_share'] if both else None
    stats['male_baseline'] = percent((adult.sex == 'Pria').sum(), len(adult))
    for category, key in [('Hernia', 'hernia'), ('Benjolan / tumor', 'lump'), ('Batu empedu', 'gallstone'),
                            (CATARACT, 'cataract')]:
        group = adult[adult.procedure_category == category]
        male, female = int((group.sex == 'Pria').sum()), int((group.sex == 'Wanita').sum())
        stats[key] = {'male': male, 'female': female, 'male_share': percent(male, male + female)}
    general_anesthesia = adult[(adult.sex == 'Wanita') & ~adult.anesthesia.isin(AWAKE_ANESTHESIA)]
    top_cause = general_anesthesia.procedure_category.value_counts().drop(OTHER_CATEGORY, errors='ignore')
    stats['female_general_anesthesia_top'] = (top_cause.index[0], int(top_cause.iloc[0])) if len(top_cause) else None
    return stats


def cataract_stats(df):
    cataracts = df[df.procedure_category == CATARACT]
    elderly = df[df.age_group == ELDERLY]
    return {
        'cataract_count': len(cataracts),
        'cataract_share': percent(len(cataracts), len(df)),
        'cataract_share_of_elderly': percent((elderly.procedure_category == CATARACT).sum(), len(elderly)),
        'cataract_tuesday_share': percent((cataracts.weekday == 'Selasa').sum(), len(cataracts)),
        'all_tuesday_share': percent((df.weekday == 'Selasa').sum(), len(df)),
        'cataract_local_anesthesia': int((cataracts.anesthesia == 'LA').sum()),
    }


def anesthesia_stats(df):
    awake = df.anesthesia.isin(AWAKE_ANESTHESIA)
    stats = {
        'awake_count': int(awake.sum()),
        'awake_share': percent(awake.sum(), len(df)),
        'spinal_share': percent((df.anesthesia == 'SAB').sum(), len(df)),
        'local_share': percent((df.anesthesia == 'LA').sum(), len(df)),
        'awake_by_age': {group: percent(awake[df.age_group == group].sum(), (df.age_group == group).sum())
                            for group in AGE_GROUPS if (df.age_group == group).any()},
    }
    for sex in ADULT_SEXES:
        is_sex = df.sex == sex
        without_cataract = is_sex & (df.procedure_category != CATARACT)
        stats[f'awake_share_{sex}'] = percent(awake[is_sex].sum(), is_sex.sum())
        stats[f'awake_share_{sex}_without_cataract'] = percent(awake[without_cataract].sum(), without_cataract.sum())
    return stats


def compute(df):
    stats = {'total': len(df), 'month_count': df.month.nunique()}
    if df.empty:
        return stats
    adult = adults(df)
    stats['male_count'] = int((adult.sex == 'Pria').sum())
    stats['female_count'] = int((adult.sex == 'Wanita').sum())
    stats['unrecorded_sex_count'] = len(df) - stats['male_count'] - stats['female_count']
    for section in (contribution_stats, quiet_month_stats, sex_stats, cataract_stats, anesthesia_stats):
        stats.update(section(df))
    return stats


def narratives(s):
    month = MONTH_NAMES[s['quiet_month']['month'] - 1]
    next_month = MONTH_NAMES[s['quiet_month']['month']]
    male, female = s['Pria'], s['Wanita']
    awake_by_age = s['awake_by_age']
    return [
        {
            'title': '1. Ginjal, "pelanggan tetap" kamar operasi',
            'what': (f'{number(s["stone_count"])} operasi batu saluran kemih ({number(s["stone_share"])}%), '
                        f'{number(s["stone_vs_average"], 1)}× rata-rata jenis operasi lain. Batu + katarak = '
                        f'{number(s["top_two_share"])}% seluruh operasi. Saat operasi {month} turun '
                        f'{number(-s["quiet_month"]["change"])}% di bawah rata-rata bulanan, operasi batu hanya turun '
                        f'{number(-s["quiet_month_stones"]["change"])}% sehingga porsinya naik ke '
                        f'{number(s["quiet_month_stone_share"])}% (tertinggi). {s["stent_removals"]} operasi batu '
                        f'({number(s["stent_removal_share_of_stones"])}%) hanya untuk melepas selang: 1 dari 10 operasi. '
                        f'{number(s["stone_productive_share"])}% pasien batu usia produktif (semua pasien: '
                        f'{number(s["all_productive_share"])}%).'),
            'why': ('Nyeri batu sulit ditunda, sehingga operasinya tetap berjalan saat operasi terjadwal lain ditunda; '
                    'penanganannya bertahap (pasang selang, lalu lepas selang).'),
            'so_what': ('Batu memakan seperempat kapasitas kamar operasi sepanjang tahun, dan pasien usia kerja harus '
                        'dua kali masuk kamar operasi.'),
            'now_what': (f'Masyarakat: cukup minum, periksa dini bila nyeri pinggang. RS: kelompokkan jadwal lepas '
                            f'selang (±{number(s["stent_removals_per_month"])} per bulan) agar tidak menyita slot operasi '
                            f'besar.'),
        },
        {
            'title': '2. Batu ginjal bukan cuma urusan pria',
            'what': (f'Batu adalah operasi nomor 1 pada pria ({number(male["stone_share"])}%) dan juga wanita '
                        f'({number(female["stone_share"])}%), gap hanya {number(s["stone_gap"])} poin. Pada wanita, batu '
                        f'melebihi katarak ({number(female["cataract_share"])}%) dan '
                        f'{number(female["stone_share"] / female["caesarean_share"], 1)}× sesar '
                        f'({number(female["caesarean_share"])}%). Polanya sama: usia tengah '
                        f'{number(male["stone_median_age"])} vs {number(female["stone_median_age"])} tahun, kembali untuk '
                        f'lepas selang {number(male["stone_stent_removal_share"])}% vs '
                        f'{number(female["stone_stent_removal_share"])}%.'),
            'why': 'Pemicunya (kurang minum, pola makan) dialami pria maupun wanita.',
            'so_what': ('Anggapan "batu ginjal penyakit pria" tidak sesuai data; wanita menjalani perjalanan penyakit '
                        'yang sama, termasuk operasi ulang.'),
            'now_what': 'Kampanye pencegahan batu ditujukan ke semua orang dewasa, termasuk wanita usia 40–50-an.',
        },
        {
            'title': '3. Hernia milik pria, batu empedu dan benjolan milik wanita',
            'what': (f'Pria menyumbang {number(s["male_baseline"])}% operasi dewasa, tetapi hernia '
                        f'{number(s["hernia"]["male_share"])}% pria ({s["hernia"]["male"]} vs {s["hernia"]["female"]}), '
                        f'{number(s["hernia"]["male_share"] - s["male_baseline"])} poin di atas rata-rata. Benjolan/tumor '
                        f'{number(100 - s["lump"]["male_share"])}% wanita ({s["lump"]["female"]} vs {s["lump"]["male"]}) '
                        f'dan batu empedu {number(100 - s["gallstone"]["male_share"])}% wanita '
                        f'({s["gallstone"]["female"]} vs {s["gallstone"]["male"]}). Benjolan adalah penyumbang terbesar '
                        f'bius total pada wanita ({s["female_general_anesthesia_top"][1]} operasi).'),
            'why': ('Hernia: bentuk dinding perut bawah dan kerja fisik berat pada pria. Batu empedu: faktor hormon pada '
                    'wanita. Benjolan wanita kemungkinan banyak dari payudara/tiroid.'),
            'so_what': ('Pria dan wanita perlu waspada terhadap keluhan yang berbeda; penyakit khas wanita di sini lebih '
                        'sering membutuhkan bius total.'),
            'now_what': ('Pria: periksakan benjolan di lipat paha. Wanita: periksa payudara sendiri (SADARI) dan '
                            'periksakan nyeri perut kanan atas.'),
        },
        {
            'title': '4. Katarak tidak pilih kasih, tetapi bisa ditunda',
            'what': (f'{s["cataract_count"]} operasi ({number(s["cataract_share"])}%), pria {s["cataract"]["male"]} vs '
                        f'wanita {s["cataract"]["female"]}: satu-satunya operasi besar yang seimbang. Katarak = '
                        f'{number(s["cataract_share_of_elderly"])}% operasi lansia (1 dari 3). '
                        f'{number(s["cataract_tuesday_share"])}% dikerjakan hari Selasa, padahal Selasa hanya '
                        f'{number(s["all_tuesday_share"])}% dari semua operasi. Pada {month} katarak turun '
                        f'{number(-s["quiet_month_cataracts"]["change"])}% di bawah rata-rata '
                        f'({s["quiet_month_cataracts"]["count"]} vs {number(s["quiet_month_cataracts"]["average"])}), lalu '
                        f'{next_month} {signed(s["next_month_cataracts"]["change"])}%. {s["cataract_local_anesthesia"]} '
                        f'dari {s["cataract_count"]} memakai bius lokal.'),
            'why': ('Katarak terkait usia, jadi menyerang pria dan wanita sama rata. Selasa tampaknya hari jadwal dokter '
                    'mata. Katarak operasi terjadwal yang bisa ditunda, sehingga paling mudah bergeser saat bulan sepi '
                    '(Maret bertepatan dengan Ramadan/Idulfitri, dugaan).'),
            'so_what': ('Usia, bukan jenis kelamin, yang menentukan; antrean katarak sangat bergantung pada jadwal satu '
                        'hari dan musim.'),
            'now_what': ('Keluarga lansia yang penglihatannya kabur bisa langsung ke poli mata; RS menyiapkan alat dan '
                            'tenaga untuk hari Selasa dan menambah jadwal setelah bulan sepi.'),
        },
        {
            'title': '5. Dua dari tiga pasien tetap sadar, makin tua makin sering',
            'what': (f'{number(s["awake_count"])} operasi ({number(s["awake_share"], 1)}%) memakai bius spinal '
                        f'({number(s["spinal_share"])}%) atau lokal ({number(s["local_share"])}%). Porsinya naik bersama '
                        f'usia: anak {number(awake_by_age[CHILD])}%, dewasa {number(awake_by_age[PRODUCTIVE_AGE])}%, '
                        f'lansia {number(awake_by_age[ELDERLY])}%. Pria {number(s["awake_share_Pria"])}% vs wanita '
                        f'{number(s["awake_share_Wanita"])}%; di luar katarak gap melebar menjadi '
                        f'{number(s["awake_share_Pria_without_cataract"])}% vs '
                        f'{number(s["awake_share_Wanita_without_cataract"])}%.'),
            'why': ('Operasi yang mengenai satu bagian tubuh (mata, saluran kemih, perut bawah) cukup dibius setempat; '
                    'anak umumnya dibius total.'),
            'so_what': 'Operasi tidak selalu berarti tidak sadar, apalagi pada lansia, kelompok yang paling sering tetap sadar.',
            'now_what': ('Pasien dan keluarga lansia yang takut dibius total bisa menanyakan pilihan bius ke dokter; RS '
                            'menyiapkan penjelasan singkat jenis bius.'),
        },
    ]


def summary_cards(s):
    awake_by_age = s['awake_by_age']
    month = MONTH_NAMES[s['quiet_month']['month'] - 1]
    return [
        {'style': '', 'title': '1 · Ginjal, pelanggan tetap',
            'value': f'{number(s["stone_share"])}% · {number(s["stone_vs_average"], 1)}×',
            'text': (f'1 dari 4 operasi karena batu, {number(s["stone_vs_average"], 1)}× rata-rata jenis lain; '
                    f'1 dari 10 operasi hanya lepas selang'),
            'action': f'Cukup minum; RS kelompokkan jadwal lepas selang (±{number(s["stent_removals_per_month"])}/bulan)'},
        {'style': 'both', 'title': '2 · Batu bukan cuma urusan pria',
            'value': f'{number(s["Pria"]["stone_share"])}% vs {number(s["Wanita"]["stone_share"])}%',
            'text': f'Nomor 1 pada pria dan wanita; pada wanita melebihi katarak ({number(s["Wanita"]["cataract_share"])}%)',
            'action': 'Kampanye pencegahan untuk semua dewasa, termasuk wanita'},
        {'style': 'both', 'title': '3 · Hernia pria, benjolan wanita',
            'value': f'{number(s["hernia"]["male_share"])}% vs {number(100 - s["lump"]["male_share"])}%',
            'text': (f'Hernia {number(s["hernia"]["male_share"])}% pria '
                    f'({signed(s["hernia"]["male_share"] - s["male_baseline"])} poin dari rata-rata); benjolan '
                    f'{number(100 - s["lump"]["male_share"])}% wanita'),
            'action': 'Pria cek benjolan lipat paha; wanita SADARI'},
        {'style': 'both', 'title': '4 · Katarak tidak pilih kasih',
            'value': f'{s["cataract"]["male"]} vs {s["cataract"]["female"]}',
            'text': (f'1 dari 3 operasi lansia; {number(s["cataract_tuesday_share"])}% hari Selasa; '
                    f'{month} {number(s["quiet_month_cataracts"]["change"])}%'),
            'action': 'Arahkan lansia ke poli mata; tambah jadwal setelah bulan sepi'},
        {'style': '', 'title': '5 · 2 dari 3 tetap sadar', 'value': f'{number(s["awake_share"], 1)}%',
            'text': f'Lansia {number(awake_by_age[ELDERLY])}% vs anak {number(awake_by_age[CHILD])}% tetap sadar',
            'action': 'Tanyakan pilihan bius ke dokter'},
    ]


if __name__ == '__main__':
    for insight in narratives(compute(load_data())):
        print(insight['title'])
        for part in ('what', 'why', 'so_what', 'now_what'):
            print(f'  {part.upper().replace("_", " ")}: {insight[part]}')
        print()
