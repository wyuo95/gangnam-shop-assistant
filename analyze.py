"""Rebuild daily data and numeric summaries from the unchanged official CSV."""
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = 'https://data.seoul.go.kr/dataList/OA-12914/F/1/datasetView.do'
YEAR = 2026

def build():
    raws = sorted((ROOT/'data/raw').glob(f'CARD_SUBWAY_MONTH_{YEAR}*.csv'))
    assert raws, 'No official source files'
    by_day = {}
    raw_count = 0
    for raw in raws:
        with raw.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                if row['역명'].strip() != '강남' or row['노선명'].strip() != '2호선': continue
                d = datetime.strptime(row['사용일자'],'%Y%m%d').date()
                assert d.year == YEAR, f'Unexpected source year: {d}'
                assert d not in by_day, f'duplicate: {d}'
                boarding, alighting = int(row['승차총승객수']), int(row['하차총승객수'])
                assert boarding >= 0 and alighting >= 0, f'negative: {d}'
                by_day[d] = {'승차':boarding,'하차':alighting}
                raw_count += 1
    first, last = min(by_day), max(by_day)
    expected = {first + timedelta(days=i) for i in range((last-first).days+1)}
    missing = sorted(expected - set(by_day))
    assert not missing, f'missing days: {missing}'
    daily = []
    for d, parts in sorted(by_day.items()):
        assert set(parts) == {'승차', '하차'}, f'incomplete: {d}'
        total = parts['승차'] + parts['하차']
        daily.append(dict(date=d.isoformat(), weekday=d.weekday(), boarding=parts['승차'],
                          alighting=parts['하차'], total=total))
    for i, r in enumerate(daily):
        r['moving_average_7'] = round(sum(x['total'] for x in daily[i-6:i+1])/7, 2) if i >= 6 else None
    def stats(rows):
        return dict(count=len(rows), total=sum(r['total'] for r in rows),
                    mean=round(sum(r['total'] for r in rows)/len(rows), 2))
    monthly = []
    for m in sorted({int(r['date'][5:7]) for r in daily}):
        rows = [r for r in daily if int(r['date'][5:7]) == m]
        entry = dict(month=m, **stats(rows))
        entry['change_pct'] = round((entry['mean']/monthly[-1]['mean']-1)*100, 2) if monthly else None
        monthly.append(entry)
    weekdays = [dict(weekday=i, **stats([r for r in daily if r['weekday']==i])) for i in range(7)]
    groups = {k:stats([r for r in daily if (r['weekday'] < 5) == (k == 'weekday')]) for k in ('weekday', 'weekend')}
    highest = max(monthly, key=lambda r:r['mean'])
    lowest = min(monthly, key=lambda r:r['mean'])
    gap = round((groups['weekday']['mean']/groups['weekend']['mean']-1)*100, 2)
    old_path = ROOT / 'data/summary.json'
    old = json.loads(old_path.read_text(encoding='utf-8')) if old_path.exists() else {}
    if old.get('period',{}).get('start','')[:4] != str(YEAR): old={}
    summary = dict(period={'start':first.isoformat(),'end':last.isoformat()}, count=len(daily),
        metrics={**stats(daily), 'weekday':groups['weekday'], 'weekend':groups['weekend'],
                 'weekday_vs_weekend_pct':gap, 'highest_month':highest, 'lowest_month':lowest,
                 'min_day':min(daily, key=lambda r:r['total']), 'max_day':max(daily, key=lambda r:r['total'])},
        trend=old.get('trend', f"{monthly[-1]['month']}월 하루 평균은 직전 달 대비 {monthly[-1]['change_pct']:+.2f}% 변화했습니다. 미래의 추세를 보장하지 않습니다."),
        observations=old.get('observations', [
            f"평일 하루 평균 {groups['weekday']['mean']:,.2f}건, 주말 {groups['weekend']['mean']:,.2f}건으로 평일이 {gap:.2f}% 많았습니다. 평일 대상 행사 계획의 참고 자료가 됩니다.",
            f"하루 평균이 가장 높은 달은 {highest['month']}월({highest['mean']:,.2f}건), 가장 낮은 달은 {lowest['month']}월({lowest['mean']:,.2f}건)이었습니다. 해당 연도의 월별 차이이며 매년 반복된다고 단정할 수 없습니다.",
            f"{monthly[-1]['month']}월 하루 평균은 {monthly[-1]['mean']:,.2f}건으로 직전 달 대비 {monthly[-1]['change_pct']:+.2f}% 변화했습니다. 행사를 계획할 때 가게 자체 방문·매출 추이도 별도로 확인해야 합니다."
        ]))
    provenance = dict(provider='서울특별시', name='서울시 지하철호선별 역별 승하차 인원 정보', url=SOURCE,
        license='이용허락범위 제한 없음', source_files=[{'file':r.name,'sha256':hashlib.sha256(r.read_bytes()).hexdigest()} for r in raws],
        encoding='UTF-8 BOM', raw_selected_rows=raw_count, checked_date='2026-12-07',
        availability='공식 월별 원본 파일 기준 2026년 1~10월. 실시간 또는 2026년 전체 자료가 아님. 11~12월은 미포함.',
        missing_days=len(missing), duplicate_rows=0, invalid_values=0,
        processing='단일 데이터셋 OA-12914의 월별 원본 10개에서 2호선·강남 정확히 일치하는 행만 선택. 일별 승차총승객수+하차총승객수. 이상치 임의 삭제·결측값 보간 없음.',
        weekday_definition='월~금 / 토~일. 공휴일을 별도 분류하지 않음.')
    data = dict(summary=summary, monthly=monthly, weekdays=weekdays, groups=groups, daily=daily, provenance=provenance)
    for p, value in [(old_path,summary),(ROOT/'data/provenance.json',provenance),(ROOT/'dist/dataset.json',data)]:
        p.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    with (ROOT/'data/gangnam_daily.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=daily[0].keys(),lineterminator="\n"); writer.writeheader(); writer.writerows(daily)
    # A shareable, reproducible SVG chart; only computed values are plotted.
    bars = []
    scale = max(r['mean'] for r in monthly)
    for i,r in enumerate(monthly):
        h = r['mean']/scale*230
        bars.append(f'<rect x="{65+i*70}" y="{290-h}" width="40" height="{h}" rx="5" fill="#07845d"/><text x="{85+i*70}" y="320" text-anchor="middle">{i+1}월</text><text x="{85+i*70}" y="{280-h}" text-anchor="middle" font-size="12">{r["mean"]:,.0f}</text>')
    (ROOT/'analysis/monthly.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="940" height="370" viewBox="0 0 940 370"><rect width="940" height="370" fill="white"/><g font-family="Malgun Gothic,sans-serif" fill="#173d35"><text x="32" y="32" font-size="22">{YEAR}년 1~10월 2호선 강남역 · 월별 하루 평균 승하차 건수</text><path d="M50 65V290H920" fill="none" stroke="#a6b7b0"/>'+''.join(bars)+'<text x="32" y="355" font-size="13">출처: 서울특별시 열린데이터광장 · 승차+하차, 중복 이용 포함 · 막대의 기준은 0건</text></g></svg>',encoding='utf-8')
    weekday_bars = []
    for i, row in enumerate(weekdays):
        height = row['mean'] / max(r['mean'] for r in weekdays) * 220
        weekday_bars.append(f'<rect x="{65+i*120}" y="{290-height}" width="65" height="{height}" fill="#07845d"/><text x="{97+i*120}" y="320" text-anchor="middle">{"월화수목금토일"[i]}요일</text><text x="{97+i*120}" y="{280-height}" text-anchor="middle">{row["mean"]:,.0f}</text>')
    (ROOT/'analysis/weekday.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="940" height="370"><rect width="940" height="370" fill="white"/><g font-family="Malgun Gothic,sans-serif" fill="#173d35"><text x="32" y="32" font-size="22">2026년 1~10월 · 요일별 하루 평균 승하차 건수</text><path d="M50 65V290H920" fill="none" stroke="#a6b7b0"/>' + ''.join(weekday_bars) + '<text x="32" y="355">출처: 서울특별시 열린데이터광장 · 2호선 강남역 · 막대 기준 0건</text></g></svg>', encoding='utf-8')
    notes = '# 강남역 이용객 분석 노트\n\n## 분석 질문\n1. 평일과 주말의 하루 평균 이용 건수는 얼마나 다른가?\n2. 월별 하루 평균 이용 건수는 어떻게 변화하는가?\n\n## 데이터와 정제\n'
    notes += f'출처: [{provenance["name"]}]({SOURCE}). {first}~{last}. 2026-12-07 확인한 공식 월별 파일의 최신 제공 범위는 1~10월이다. 2026년 전체 또는 실시간 자료가 아니다. 동일 데이터셋의 월별 원본 {len(raws)}개를 사용했다. 원본과 정제본 UTF-8 BOM. 원본 선택 행 {raw_count}개를 날짜순 일별 {len(daily)}행으로 정리했다. 승차총승객수와 하차총승객수를 더했다. 날짜 누락·중복·음수는 발견되지 않았다. 이상치는 실제 관측치일 수 있으므로 제거하지 않는다. 7일 이동평균은 해당 날짜 포함 직전 7일이며 처음 6일은 비워 둔다. 전월 대비 변화율은 월별 하루 평균을 기준으로 계산한다.\n\n## 관찰과 해석\n'
    notes += '\n\n'.join(f'{i+1}. {v}' for i,v in enumerate(summary['observations']))
    notes += '\n\n## 반복 패턴\n요일별 하루 평균: '+', '.join(f'{"월화수목금토일"[r["weekday"]]} {r["mean"]:,.2f}건' for r in weekdays)+'. 평일·주말 차이는 집계에서 관찰되지만 모든 주에 동일하다는 의미는 아니다.\n\n![요일별 반복 패턴](weekday.svg)\n\n![월별 하루 평균](monthly.svg)\n\n## 한계\n1. 승하차 합계는 고유 방문자 수·매출이 아니며 왕복·반복 이용을 포함한다.\n2. 2호선만 포함하며 신분당선·다른 교통수단·가게 방문 여부를 알 수 없다.\n3. 한 해 자료이며 평일 공휴일과 날씨·행사 등 원인을 통제하지 않았다. 인과관계나 미래 매출을 추정할 수 없다.\n\n## 재현\n저장소 루트에서 `python analyze.py`. 원본은 수정하지 않으며 summary.json의 trend와 observations는 기존 값을 유지한다. 데이터가 바뀌면 이 두 서술 항목은 별도로 검토해야 한다.\n'
    notes = notes.replace('한 해 자료이며','1~10월 자료만 포함하며').replace('관찰되지만','관찰되지만')
    (ROOT/'analysis/분석노트.md').write_text(notes,encoding='utf-8')
    print(json.dumps({'period':summary['period'],'count':len(daily),'raw_rows':raw_count,'metrics':summary['metrics']},ensure_ascii=True))

if __name__ == '__main__': build()
