"""Independent raw-file reconciliation and period boundary checks."""
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
from core.data import DATA, query_period

root=Path(__file__).resolve().parent
raw={}
for p in (root/'data/raw').glob('*.csv'):
    for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
        if r['노선명']=='2호선' and r['역명']=='강남':
            day=datetime.strptime(r['사용일자'],'%Y%m%d').date().isoformat()
            assert day not in raw, f'duplicate source: {day}'
            raw[day]=int(r['승차총승객수'])+int(r['하차총승객수'])
assert len(raw)==304
assert min(raw)=='2026-01-01' and max(raw)=='2026-10-31'
assert sum(raw.values())==DATA['summary']['metrics']['total']==46429896
for row in DATA['daily']: assert raw[row['date']]==row['total']
for entry in DATA['monthly']:
    values=[v for day,v in raw.items() if int(day[5:7])==entry['month']]
    assert sum(values)==entry['total']
    assert round(sum(values)/len(values),2)==entry['mean']
for file in DATA['provenance']['source_files']:
    assert hashlib.sha256((root/'data/raw'/file['file']).read_bytes()).hexdigest()==file['sha256']
for start,end in [('2026-01-01','2026-01-01'),('2026-03-01','2026-03-07'),('2026-10-01','2026-10-31')]:
    result=query_period(start,end)
    expected=[v for k,v in raw.items() if start<=k<=end]
    assert result['sum']==sum(expected) and result['count']==len(expected)
    print(json.dumps(result,ensure_ascii=True))
for start,end in [('2026-11-01','2026-11-07'),('2025-12-31','2026-01-02'),('2026-03-07','2026-03-01'),('2026-02-30','2026-03-01')]:
    try: query_period(start,end)
    except ValueError: pass
    else: raise AssertionError(f'Invalid period accepted: {start}, {end}')
print('PASS: 304 raw days, 10 monthly totals/means, original SHA256, inclusive ranges, invalid/outside dates.')
