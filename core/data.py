import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT/'dist/dataset.json').read_text(encoding='utf-8'))

def query_period(start: str, end: str):
    """Inclusive exact date range. Never silently truncate out-of-range requests."""
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if first.isoformat() != start or last.isoformat() != end:
        raise ValueError('날짜는 YYYY-MM-DD 형식이어야 합니다.')
    if first > last:
        raise ValueError('시작일은 종료일보다 늦을 수 없습니다.')
    period = DATA["summary"]["period"]
    if start < period["start"] or end > period["end"]:
        raise ValueError(f'자료가 없습니다. {period["start"]}부터 {period["end"]}까지만 조회할 수 있습니다.')
    rows = [r for r in DATA['daily'] if start <= r['date'] <= end]
    if not rows:
        raise ValueError('해당 기간에 자료가 없습니다.')
    total = sum(r['total'] for r in rows)
    return dict(start=start,end=end,count=len(rows),sum=total,mean=round(total/len(rows),2),
                unit='승차+하차 건수',station='2호선 강남역')
