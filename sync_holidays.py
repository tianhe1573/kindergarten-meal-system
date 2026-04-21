# -*- coding: utf-8 -*-
"""从中国节假日API自动获取法定节假日数据，存入holiday_data表"""
import urllib.request
import json
from datetime import date
from db.database import SessionLocal
from db.models import HolidayData

def fetch_china_holidays(year: int) -> dict:
    """从 timor.tech API 获取中国法定节假日"""
    url = f"https://timor.tech/api/holiday/year/{year}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def sync_holidays(year: int) -> int:
    """同步指定年份的节假日数据，返回新增/更新记录数"""
    data = fetch_china_holidays(year)
    if data.get("code") != 0:
        print(f"API返回错误: code={data.get('code')}")
        return 0

    db = SessionLocal()
    count = 0
    for day_key, info in data.get("holiday", {}).items():
        d = date.fromisoformat(info["date"])
        htype = "holiday" if info["holiday"] else "workday"
        desc = info.get("name", "") or ""

        # 查询是否已存在
        existing = db.query(HolidayData).filter(HolidayData.date == d).first()
        if existing:
            existing.holiday_type = htype
            existing.description = desc
        else:
            db.add(HolidayData(date=d, holiday_type=htype, description=desc))
            count += 1

    db.commit()
    db.close()
    return count


if __name__ == "__main__":
    import sys
    years = [2026]
    if len(sys.argv) > 1:
        years = [int(y) for y in sys.argv[1:]]

    total = 0
    for year in years:
        n = sync_holidays(year)
        print(f"{year}年: 新增 {n} 条记录")
        total += n

    print(f"完成，共新增 {total} 条")
