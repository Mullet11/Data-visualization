import charts
from dataset import ROOT, load_data

OUTPUT_DIR = ROOT / 'output' / 'charts'
EXPORTS = {
    'insight_1_top_procedures': (charts.top_procedures, 560),
    'insight_2_stone_share_by_sex': (charts.stone_share_by_sex, 420),
    'insight_3_sex_gap_by_procedure': (charts.sex_gap_by_procedure, 620),
    'insight_4_cataract_age_curve': (charts.cataract_age_curve, 420),
    'insight_5_awake_gauges': (charts.awake_gauges, 360),
    'insight_5_awake_by_age': (charts.awake_by_age, 200),
}
WIDTH = 900
SCALE = 2.5


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = load_data()
    for name, (build_chart, height) in EXPORTS.items():
        fig = build_chart(df, height=height)
        if fig.layout.title.text:
            fig.update_layout(title_y=1 - 14 / height, margin_t=fig.layout.margin.t + 16)
        fig.update_layout(width=WIDTH)
        fig.write_image(OUTPUT_DIR / f'{name}.png', scale=SCALE)
        print(f'saved output/charts/{name}.png')


if __name__ == '__main__':
    main()
