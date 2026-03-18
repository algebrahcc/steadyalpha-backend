from sqladmin import ModelView
from app.models.bond import BondBasic, BondDaily

class BondBasicAdmin(ModelView, model=BondBasic):
    column_list = [
        BondBasic.code,
        BondBasic.name,
        BondBasic.stock_code,
        BondBasic.stock_name,
        BondBasic.rating,
        BondBasic.issue_amount,
        BondBasic.year_left,
        BondBasic.market_cd
    ]
    column_searchable_list = [
        BondBasic.code,
        BondBasic.name,
        BondBasic.stock_code,
        BondBasic.stock_name
    ]
    column_filters = [
        BondBasic.rating,
        BondBasic.market_cd
    ]

class BondDailyAdmin(ModelView, model=BondDaily):
    column_list = [
        BondDaily.date,
        BondDaily.code,
        BondDaily.close,
        BondDaily.amount,
        BondDaily.premium_rate,
        BondDaily.double_low,
        BondDaily.ytm,
        BondDaily.curr_iss_amt
    ]
    column_searchable_list = [
        BondDaily.code
    ]
    column_filters = [
        BondDaily.date
    ]
