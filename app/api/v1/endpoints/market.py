from typing import Optional, List
from multiprocessing import Process
from datetime import date, timedelta
from fastapi import APIRouter, Depends, BackgroundTasks, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, func
from app.db.session import get_db
from app.services.jsl_crawler import run_jsl_crawler_job
from app.core.response import success
from app.models.bond import BondBasic, BondDaily

router = APIRouter()

def _latest_trade_date(d: date) -> date:
    try:
        import akshare as ak
        import pandas as pd

        df = ak.tool_trade_date_hist_sina()
        if df is None or df.empty:
            return d
        col = "trade_date" if "trade_date" in df.columns else df.columns[0]
        s = pd.to_datetime(df[col], errors="coerce").dt.date
        s = s.dropna()
        s = s[s <= d]
        if s.empty:
            return d
        return s.max()
    except Exception:
        wd = d.weekday()
        if wd == 5:
            return d - timedelta(days=1)
        if wd == 6:
            return d - timedelta(days=2)
        return d

def run_crawler_task():
    process = Process(target=run_jsl_crawler_job, daemon=True)
    process.start()

@router.post("/fetch/jsl", summary="手动触发集思录转债数据抓取")
def trigger_jsl_fetch(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    触发后台任务抓取集思录数据并入库
    """
    background_tasks.add_task(run_crawler_task)
    return success(message="集思录数据抓取任务已启动")

@router.get("/bonds", response_model=None, summary="获取转债实时行情列表")
def get_bond_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    sort_by: str = Query("double_low", description="排序字段: double_low, price, premium_rate, increase_rt"),
    order: str = Query("asc", description="排序方向: asc, desc"),
    keyword: Optional[str] = Query(None, description="搜索关键字(代码/名称)"),
    trade_date: Optional[date] = Query(None, description="查询日期(YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    分页查询转债实时行情
    """
    if trade_date:
        target_date = _latest_trade_date(trade_date)
    else:
        target_date = _latest_trade_date(date.today())
        
    latest_date = (
        db.query(BondDaily.date)
        .filter(BondDaily.date <= target_date)
        .order_by(BondDaily.date.desc())
        .limit(1)
        .scalar()
    )
    
    if not latest_date:
        return success(data={"total": 0, "items": []})

    # 2. 构建查询
    query = db.query(
        BondBasic.code,
        BondBasic.name,
        BondDaily.close.label("price"),
        BondDaily.increase_rt,
        BondDaily.volume,
        BondDaily.amount,
        BondDaily.turnover_rt,
        BondBasic.stock_code,
        BondBasic.stock_name,
        BondDaily.sprice,
        BondDaily.sincrease_rt,
        BondDaily.pb,
        BondDaily.convert_value,
        BondDaily.premium_rate,
        BondDaily.double_low,
        BondDaily.ytm,
        BondDaily.curr_iss_amt,
        BondBasic.year_left,
        BondBasic.rating,
        BondDaily.redeem_icon
    ).join(BondDaily, BondBasic.code == BondDaily.code).filter(
        BondDaily.date == latest_date
    )

    # 3. 筛选
    if keyword:
        query = query.filter(
            (BondBasic.code.ilike(f"%{keyword}%")) | 
            (BondBasic.name.ilike(f"%{keyword}%")) |
            (BondBasic.stock_code.ilike(f"%{keyword}%")) |
            (BondBasic.stock_name.ilike(f"%{keyword}%"))
        )

    # 4. 排序
    # 映射排序字段
    sort_field_map = {
        "price": BondDaily.close,
        "double_low": BondDaily.double_low,
        "premium_rate": BondDaily.premium_rate,
        "increase_rt": BondDaily.increase_rt,
        "curr_iss_amt": BondDaily.curr_iss_amt,
        "ytm": BondDaily.ytm,
        "turnover_rt": BondDaily.turnover_rt
    }
    
    sort_column = sort_field_map.get(sort_by, BondDaily.double_low)
    if order == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(asc(sort_column))

    # 5. 分页
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    
    # 6. 格式化结果
    result_items = []
    for item in items:
        result_items.append({
            "code": item.code,
            "name": item.name,
            "price": item.price,
            "increase_rt": item.increase_rt,
            "volume": item.volume,
            "amount": item.amount,
            "turnover_rt": item.turnover_rt,
            "stock_code": item.stock_code,
            "stock_name": item.stock_name,
            "sprice": item.sprice,
            "sincrease_rt": item.sincrease_rt,
            "pb": item.pb,
            "convert_value": item.convert_value,
            "premium_rate": item.premium_rate,
            "double_low": item.double_low,
            "ytm": item.ytm,
            "curr_iss_amt": item.curr_iss_amt,
            "year_left": item.year_left,
            "rating": item.rating,
            "redeem_icon": item.redeem_icon
        })

    return success(
        data={"total": total, "items": result_items, "data_date": str(latest_date)}
    )


def _get_prev_trade_date(db: Session, ref_date: date) -> Optional[date]:
    """获取 ref_date 的前一个有数据的交易日"""
    result = (
        db.query(BondDaily.date)
        .filter(BondDaily.date < ref_date)
        .order_by(BondDaily.date.desc())
        .limit(1)
        .scalar()
    )
    return result


@router.get("/dashboard", response_model=None, summary="转债行情看板：前一日因子筛选与今日涨幅表现")
def get_dashboard(
    trade_date: Optional[date] = Query(None, description="今日日期，默认取最新交易日"),
    top_n: int = Query(20, ge=5, le=50, description="每个因子取前N支"),
    db: Session = Depends(get_db)
):
    """
    行情看板核心接口：
    - 取前一交易日数据，按各因子（双低、低溢价率、高YTM、低价格）筛选 top_n 支
    - 统计这些转债在今日的涨幅表现（均值、中位数、分布）
    - 同时返回今日市场整体概况（涨跌分布、均值等）
    """
    # 确定今日和昨日交易日
    if trade_date:
        today = _latest_trade_date(trade_date)
    else:
        today = _latest_trade_date(date.today())

    today_date = (
        db.query(BondDaily.date)
        .filter(BondDaily.date <= today)
        .order_by(BondDaily.date.desc())
        .limit(1)
        .scalar()
    )
    if not today_date:
        return success(data={"error": "no data"})

    prev_date = _get_prev_trade_date(db, today_date)
    if not prev_date:
        return success(data={"error": "no previous date data"})

    # ---- 今日全市场快照 ----
    today_rows = (
        db.query(
            BondBasic.code,
            BondBasic.name,
            BondDaily.increase_rt,
            BondDaily.close.label("price"),
            BondDaily.premium_rate,
            BondDaily.double_low,
            BondDaily.ytm,
            BondDaily.turnover_rt,
            BondDaily.amount,
        )
        .join(BondDaily, BondBasic.code == BondDaily.code)
        .filter(BondDaily.date == today_date)
        .filter(BondDaily.amount > 0)  # 过滤未上市/成交为0的转债（用amount判断，volume字段为空）
        .all()
    )

    today_map = {r.code: (r.increase_rt if r.increase_rt is not None else 0) for r in today_rows}
    total_count = len(today_rows)
    rise_count = sum(1 for v in today_map.values() if v > 0)
    fall_count = sum(1 for v in today_map.values() if v < 0)
    flat_count  = total_count - rise_count - fall_count

    # 等权涨跌幅（所有转债涨跌幅均值，每支等权重）
    eq_values = [r.increase_rt for r in today_rows if r.increase_rt is not None]
    eq_increase = round(sum(eq_values) / len(eq_values), 3) if eq_values else 0

    # 总成交额（亿元）
    total_amount = sum(r.amount for r in today_rows if r.amount is not None)
    total_amount_yi = round(total_amount / 1e8, 2) if total_amount else 0

    # 价格中位数
    prices = sorted([r.price for r in today_rows if r.price is not None])
    n_p = len(prices)
    price_median = round(
        prices[n_p // 2] if n_p % 2 else (prices[n_p//2-1] + prices[n_p//2]) / 2, 2
    ) if prices else None

    # 溢价率中位数
    premiums = sorted([r.premium_rate for r in today_rows if r.premium_rate is not None])
    n_pr = len(premiums)
    premium_median = round(
        premiums[n_pr // 2] if n_pr % 2 else (premiums[n_pr//2-1] + premiums[n_pr//2]) / 2, 2
    ) if premiums else None

    # 涨幅分布区间
    buckets = {"-5以下": 0, "-5到-2": 0, "-2到0": 0, "0到2": 0, "2到5": 0, "5以上": 0}
    for v in today_map.values():
        if v < -5:
            buckets["-5以下"] += 1
        elif v < -2:
            buckets["-5到-2"] += 1
        elif v < 0:
            buckets["-2到0"] += 1
        elif v < 2:
            buckets["0到2"] += 1
        elif v < 5:
            buckets["2到5"] += 1
        else:
            buckets["5以上"] += 1

    # ========== 新增：分层统计分析 ==========
    # 1. 按价格区间统计涨幅
    price_ranges = {
        "<100元": {"items": [], "sum": 0},
        "100-110元": {"items": [], "sum": 0},
        "110-120元": {"items": [], "sum": 0},
        "120-130元": {"items": [], "sum": 0},
        "130-150元": {"items": [], "sum": 0},
        "150-200元": {"items": [], "sum": 0},
        "200-300元": {"items": [], "sum": 0},
        ">300元": {"items": [], "sum": 0},
    }
    for r in today_rows:
        if r.price is None or r.increase_rt is None:
            continue
        if r.price < 100:
            key = "<100元"
        elif r.price < 110:
            key = "100-110元"
        elif r.price < 120:
            key = "110-120元"
        elif r.price < 130:
            key = "120-130元"
        elif r.price < 150:
            key = "130-150元"
        elif r.price < 200:
            key = "150-200元"
        elif r.price < 300:
            key = "200-300元"
        else:
            key = ">300元"
        price_ranges[key]["items"].append(r.increase_rt)
        price_ranges[key]["sum"] += r.increase_rt

    price_range_stats = []
    for label, data in price_ranges.items():
        count = len(data["items"])
        avg = round(data["sum"] / count, 3) if count > 0 else None
        price_range_stats.append({"range": label, "count": count, "avg_increase": avg})

    # 2. 按溢价率分层统计
    premium_layers = {
        "低溢价(<10%)": {"items": [], "sum": 0},
        "中溢价(10-30%)": {"items": [], "sum": 0},
        "高溢价(>30%)": {"items": [], "sum": 0},
    }
    for r in today_rows:
        if r.premium_rate is None or r.increase_rt is None:
            continue
        if r.premium_rate < 10:
            key = "低溢价(<10%)"
        elif r.premium_rate <= 30:
            key = "中溢价(10-30%)"
        else:
            key = "高溢价(>30%)"
        premium_layers[key]["items"].append(r.increase_rt)
        premium_layers[key]["sum"] += r.increase_rt

    premium_layer_stats = []
    for label, data in premium_layers.items():
        count = len(data["items"])
        avg = round(data["sum"] / count, 3) if count > 0 else None
        premium_layer_stats.append({"layer": label, "count": count, "avg_increase": avg})

    # 3. 按规模分层统计
    amt_layers = {
        "小规模(<3亿)": {"items": [], "sum": 0},
        "中规模(3-10亿)": {"items": [], "sum": 0},
        "大规模(>10亿)": {"items": [], "sum": 0},
    }
    for r in today_rows:
        # 需要从 BondBasic 获取 curr_iss_amt，这里用 today_rows 的 join 查询补充
        pass  # 稍后处理

    # 重新查询带规模的今日数据
    today_rows_with_amt = (
        db.query(
            BondBasic.code,
            BondDaily.increase_rt,
            BondDaily.curr_iss_amt,
        )
        .join(BondDaily, BondBasic.code == BondDaily.code)
        .filter(BondDaily.date == today_date)
        .filter(BondDaily.amount > 0)  # 过滤未上市/成交为0的转债（用amount判断，volume字段为空）
        .all()
    )

    amt_layers = {
        "小规模(<3亿)": {"items": [], "sum": 0},
        "中规模(3-10亿)": {"items": [], "sum": 0},
        "大规模(>10亿)": {"items": [], "sum": 0},
    }
    for r in today_rows_with_amt:
        if r.curr_iss_amt is None or r.increase_rt is None:
            continue
        if r.curr_iss_amt < 3:
            key = "小规模(<3亿)"
        elif r.curr_iss_amt <= 10:
            key = "中规模(3-10亿)"
        else:
            key = "大规模(>10亿)"
        amt_layers[key]["items"].append(r.increase_rt)
        amt_layers[key]["sum"] += r.increase_rt

    amt_layer_stats = []
    for label, data in amt_layers.items():
        count = len(data["items"])
        avg = round(data["sum"] / count, 3) if count > 0 else None
        amt_layer_stats.append({"layer": label, "count": count, "avg_increase": avg})

    # ---- 前一日数据 ----
    prev_rows = (
        db.query(
            BondBasic.code,
            BondBasic.name,
            BondDaily.close.label("price"),
            BondDaily.premium_rate,
            BondDaily.double_low,
            BondDaily.ytm,
            BondDaily.curr_iss_amt,
        )
        .join(BondDaily, BondBasic.code == BondDaily.code)
        .filter(BondDaily.date == prev_date)
        .filter(BondDaily.amount > 0)  # 过滤未上市/成交为0的转债（用amount判断，volume字段为空）
        .all()
    )

    def calc_factor_perf(codes: List[str], label: str):
        """计算指定转债集合在今日的涨幅统计"""
        perfs = [today_map[c] for c in codes if c in today_map]
        if not perfs:
            return {"label": label, "count": 0, "avg": None, "median": None,
                    "rise": 0, "fall": 0, "items": []}
        perfs_sorted = sorted(perfs)
        n = len(perfs_sorted)
        median = perfs_sorted[n // 2] if n % 2 else (perfs_sorted[n//2-1] + perfs_sorted[n//2]) / 2
        items = [
            {"code": c, "name": next((r.name for r in prev_rows if r.code == c), c),
             "increase_rt": today_map.get(c)}
            for c in codes if c in today_map
        ]
        items.sort(key=lambda x: (x["increase_rt"] or 0), reverse=True)
        return {
            "label": label,
            "count": len(perfs),
            "avg": round(sum(perfs) / len(perfs), 3),
            "median": round(median, 3),
            "rise": sum(1 for v in perfs if v > 0),
            "fall": sum(1 for v in perfs if v < 0),
            "items": items[:10]  # 只返回前10条用于展示
        }

    # 因子1：双低前N（双低越低越好）
    dl_sorted = sorted(
        [r for r in prev_rows if r.double_low is not None],
        key=lambda r: r.double_low
    )[:top_n]
    factor_double_low = calc_factor_perf([r.code for r in dl_sorted], f"昨日双低前{top_n}")

    # 因子2：低溢价率前N
    pr_sorted = sorted(
        [r for r in prev_rows if r.premium_rate is not None],
        key=lambda r: r.premium_rate
    )[:top_n]
    factor_low_premium = calc_factor_perf([r.code for r in pr_sorted], f"昨日低溢价前{top_n}")

    # 因子3：高YTM前N（到期收益率越高越好）
    ytm_sorted = sorted(
        [r for r in prev_rows if r.ytm is not None],
        key=lambda r: r.ytm,
        reverse=True
    )[:top_n]
    factor_high_ytm = calc_factor_perf([r.code for r in ytm_sorted], f"昨日高YTM前{top_n}")

    # 因子4：低价格前N（价格越低越好，偏债性）
    price_sorted = sorted(
        [r for r in prev_rows if r.price is not None],
        key=lambda r: r.price
    )[:top_n]
    factor_low_price = calc_factor_perf([r.code for r in price_sorted], f"昨日低价前{top_n}")

    # 因子5：小规模前N（剩余规模越小，流动性博弈）
    amt_sorted = sorted(
        [r for r in prev_rows if r.curr_iss_amt is not None and r.curr_iss_amt > 0],
        key=lambda r: r.curr_iss_amt
    )[:top_n]
    factor_small_amt = calc_factor_perf([r.code for r in amt_sorted], f"昨日小规模前{top_n}")

    return success(data={
        "today_date": str(today_date),
        "prev_date": str(prev_date),
        "market_overview": {
            "total": total_count,
            "rise": rise_count,
            "fall": fall_count,
            "flat": flat_count,
            "eq_increase": eq_increase,
            "total_amount_yi": total_amount_yi,
            "price_median": price_median,
            "premium_median": premium_median,
            "distribution": [
                {"range": k, "count": v} for k, v in buckets.items()
            ]
        },
        "layer_analysis": {
            "price_range": price_range_stats,
            "premium_layer": premium_layer_stats,
            "amt_layer": amt_layer_stats,
        },
        "factors": [
            factor_double_low,
            factor_low_premium,
            factor_high_ytm,
            factor_low_price,
            factor_small_amt,
        ]
    })
