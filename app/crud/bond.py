from typing import List, Dict, Any, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from app.models.bond import BondBasic, BondDaily

def parse_float(value: Any) -> Optional[float]:
    """安全解析浮点数"""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

def parse_date(value: Any) -> Optional[date]:
    """安全解析日期字符串 (YYYY-MM-DD)"""
    if value is None or value == "":
        return None
    try:
        if isinstance(value, str):
            return datetime.strptime(value, "%Y-%m-%d").date()
        return value
    except (ValueError, TypeError):
        return None

def upsert_bonds(db: Session, bond_data_list: List[Dict[str, Any]], target_date: date):
    """
    批量更新转债数据 (同时更新基础表和日线表)
    """
    
    basic_records = []
    daily_records = []
    
    for item in bond_data_list:
        # 1. 基础信息映射
        # 注意：JSL 返回的 'maturity_dt' 示例 "2032-03-08"
        basic_records.append({
            "code": item["bond_id"],
            "name": item["bond_nm"],
            "stock_code": item["stock_id"],
            "stock_name": item["stock_nm"],
            "issue_date": parse_date(item.get("list_dt")), # 上市日期作为近似发行日，或者需要另找字段
            "maturity_date": parse_date(item.get("maturity_dt")),
            "issue_amount": parse_float(item.get("orig_iss_amt")), # 发行规模
            "rating": item.get("rating_cd"),
            "convert_price": parse_float(item.get("convert_price")),
            "force_redeem_price": parse_float(item.get("force_redeem_price")),
            "put_back_price": parse_float(item.get("put_convert_price")),
            "year_left": parse_float(item.get("year_left")),
            "market_cd": item.get("market_cd"),
        })
        
        # 2. 日线行情映射
        # 注意：JSL volume 是成交额(万元)，volume 在示例中是 30839.88 (万元) -> 3.08亿
        # 示例数据中 "volume": 30839.88, "svolume": 14775.47 (正股成交额?)
        # 另外注意 "price": 122
        daily_records.append({
            "date": target_date,
            "code": item["bond_id"],
            "open": None, # JSL列表页没有开盘价
            "high": None, # JSL列表页没有最高价
            "low": None,  # JSL列表页没有最低价
            "close": parse_float(item.get("price")),
            "increase_rt": parse_float(item.get("increase_rt")),
            "amount": parse_float(item.get("volume")) * 10000 if item.get("volume") else None, # 万元 -> 元
            "volume": None, # 列表页无手数
            "turnover_rt": parse_float(item.get("turnover_rt")),
            "sprice": parse_float(item.get("sprice")),
            "sincrease_rt": parse_float(item.get("sincrease_rt")),
            "pb": parse_float(item.get("pb")),
            "convert_value": parse_float(item.get("convert_value")),
            "premium_rate": parse_float(item.get("premium_rt")),
            "double_low": parse_float(item.get("dblow")),
            "ytm": parse_float(item.get("ytm_rt")),
            "curr_iss_amt": parse_float(item.get("curr_iss_amt")),
            "redeem_icon": item.get("redeem_icon"),
        })

    # 3. 批量 Upsert 基础表
    if basic_records:
        stmt_basic = insert(BondBasic).values(basic_records)
        stmt_basic = stmt_basic.on_conflict_do_update(
            index_elements=['code'],
            set_={
                "name": stmt_basic.excluded.name,
                "stock_code": stmt_basic.excluded.stock_code,
                "stock_name": stmt_basic.excluded.stock_name,
                "rating": stmt_basic.excluded.rating,
                "maturity_date": stmt_basic.excluded.maturity_date,
                "convert_price": stmt_basic.excluded.convert_price,
                "force_redeem_price": stmt_basic.excluded.force_redeem_price,
                "put_back_price": stmt_basic.excluded.put_back_price,
                "issue_amount": stmt_basic.excluded.issue_amount,
                "year_left": stmt_basic.excluded.year_left,
                "market_cd": stmt_basic.excluded.market_cd,
            }
        )
        db.execute(stmt_basic)
        
    # 4. 批量 Upsert 日线表
    if daily_records:
        stmt_daily = insert(BondDaily).values(daily_records)
        stmt_daily = stmt_daily.on_conflict_do_update(
            index_elements=['date', 'code'],
            set_={
                "close": stmt_daily.excluded.close,
                "increase_rt": stmt_daily.excluded.increase_rt,
                "amount": stmt_daily.excluded.amount,
                "turnover_rt": stmt_daily.excluded.turnover_rt,
                "sprice": stmt_daily.excluded.sprice,
                "sincrease_rt": stmt_daily.excluded.sincrease_rt,
                "pb": stmt_daily.excluded.pb,
                "convert_value": stmt_daily.excluded.convert_value,
                "premium_rate": stmt_daily.excluded.premium_rate,
                "double_low": stmt_daily.excluded.double_low,
                "ytm": stmt_daily.excluded.ytm,
                "curr_iss_amt": stmt_daily.excluded.curr_iss_amt,
                "redeem_icon": stmt_daily.excluded.redeem_icon,
            }
        )
        db.execute(stmt_daily)
    
    db.commit()
