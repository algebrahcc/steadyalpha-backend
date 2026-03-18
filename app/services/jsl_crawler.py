import sys
import os
import time
import json
from datetime import date, timedelta
from sqlalchemy.orm import Session

# 将 backend 目录加入 python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.crud.bond import upsert_bonds
from app.core.config import settings

# 尝试导入 playwright，如果失败则使用备用方案
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# 备用方案：使用 requests
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

JSL_URL = "https://www.jisilu.cn/data/cbnew/cb_list_new/"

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

def _try_fill(page, selectors, value):
    for sel in selectors:
        locator = page.locator(sel)
        if locator.count() > 0:
            locator.first.fill(value)
            return True
    return False

def _try_click_login(page):
    try:
        page.get_by_role("button", name="登录").click()
        return True
    except Exception:
        for sel in ["button[type='submit']", "input[type='submit']"]:
            locator = page.locator(sel)
            if locator.count() > 0:
                locator.first.click()
                return True
    return False

def _extract_rows(payload):
    if not isinstance(payload, dict):
        return None
    rows = payload.get("rows")
    if isinstance(rows, list):
        return rows
    data = payload.get("data")
    if isinstance(data, list):
        # 兼容另一种结构
        return [{"cell": r} if isinstance(r, dict) and "cell" not in r else r for r in data]
    return None

def _fetch_json_via_xhr(context, url):
    try:
        # 追加时间戳避免缓存
        ts_url = f"{url}?___jsl=LST___t={int(time.time()*1000)}"
        resp = context.request.get(
            ts_url,
            timeout=60000,
            headers={
                "accept": "application/json, text/javascript, */*; q=0.01",
                "x-requested-with": "XMLHttpRequest",
                "referer": "https://www.jisilu.cn/data/cbnew/",
            },
        )
        ctype = resp.headers.get("content-type", "")
        text = resp.text()
        if "application/json" in ctype:
            return resp.json()
        # 有时返回 text/html 的json字符串
        try:
            return json.loads(text)
        except Exception:
            # 返回的是登录页面或空
            return None
    except Exception:
        return None

def _fetch_json_via_page(page, url):
    try:
        # 通过页面上下文发起 fetch，复用 cookie 与 headers
        ts_url = f"{url}?___jsl=LST___t={int(time.time()*1000)}"
        script = """
          (u) => fetch(u, {
            headers: {
              'x-requested-with': 'XMLHttpRequest',
              'accept': 'application/json, text/javascript, */*; q=0.01',
              'referer': 'https://www.jisilu.cn/data/cbnew/'
            },
            credentials: 'include'
          }).then(r => r.text())
        """
        text = page.evaluate(script, ts_url)
        try:
            return json.loads(text)
        except Exception:
            return None
    except Exception:
        return None

def login_jsl(page, username: str, password: str) -> bool:
    if not username or not password:
        return False
    page.goto("https://www.jisilu.cn/account/login/", wait_until="networkidle")
    user_ok = _try_fill(page, ["input[name='user_name']", "input[name='username']", "#username", "input[type='text']"], username)
    pass_ok = _try_fill(page, ["input[name='password']", "#password", "input[type='password']"], password)
    if not user_ok:
        locator = page.locator('xpath=/html/body/div[3]/div/div/div[1]/div[1]/div[3]/form/div[2]/input')
        if locator.count() > 0:
            locator.first.fill(username)
            user_ok = True
    if not pass_ok:
        locator = page.locator('xpath=/html/body/div[3]/div/div/div[1]/div[1]/div[3]/form/div[3]/input')
        if locator.count() > 0:
            locator.first.fill(password)
            pass_ok = True
    if not (user_ok and pass_ok):
        return False
    captcha = page.locator("input[name='code_verify'][type='text']")
    if captcha.count() > 0 and captcha.first.is_visible():
        print("检测到验证码，无法自动登录")
        return False
    remember = page.locator('xpath=/html/body/div[3]/div/div/div[1]/div[1]/div[3]/form/div[5]/div[1]/input')
    if remember.count() > 0:
        remember.first.check()
    terms = page.locator('xpath=/html/body/div[3]/div/div/div[1]/div[1]/div[3]/form/div[5]/div[2]/input')
    if terms.count() > 0:
        terms.first.check()
    clicked = _try_click_login(page)
    if not clicked:
        login_btn = page.locator('xpath=/html/body/div[3]/div/div/div[1]/div[1]/div[3]/form/div[6]/a')
        if login_btn.count() > 0:
            login_btn.first.click()
            clicked = True
    if not clicked:
        page.keyboard.press("Enter")
    try:
        resp = page.wait_for_response(lambda r: "login_process" in r.url, timeout=8000)
        data = resp.json()
        if isinstance(data, dict) and str(data.get("status")) in ("1", "true", "True"):
            return True
        if isinstance(data, dict):
            msg = data.get("msg")
            if msg:
                print(f"登录失败原因: {msg}")
    except Exception:
        pass
    page.wait_for_timeout(2000)
    return "login" not in page.url

def apply_cookie_login(context, cookie_str: str) -> bool:
    if not cookie_str:
        return False
    cookies = []
    for part in cookie_str.split(";"):
        if "=" not in part:
            continue
        name, value = part.split("=", 1)
        name = name.strip()
        value = value.strip()
        if not name:
            continue
        cookies.append({
            "name": name,
            "value": value,
            "domain": ".jisilu.cn",
            "path": "/"
        })
    if not cookies:
        return False
    context.add_cookies(cookies)
    return True

def _fetch_with_requests(url, cookies=None):
    """
    使用 requests 库获取数据（Playwright 不可用时备用）
    """
    if not REQUESTS_AVAILABLE:
        return None
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
            "accept": "application/json, text/javascript, */*; q=0.01",
            "referer": "https://www.jisilu.cn/data/cbnew/",
        }
        ts_url = f"{url}?___jsl=LST___t={int(time.time()*1000)}"
        resp = requests.get(ts_url, headers=headers, cookies=cookies, timeout=60)
        if resp.status_code == 200:
            try:
                return resp.json()
            except:
                return None
        return None
    except Exception as e:
        print(f"Requests 获取失败: {e}")
        return None

def fetch_and_save_jsl_data(db: Session):
    """
    使用 Playwright 抓取集思录转债数据并入库
    如果 Playwright 不可用，使用 requests 作为备用
    """
    target_date = _latest_trade_date(date.today())
    print(f"[{target_date}] 开始抓取集思录数据...")
    
    # 如果 Playwright 不可用，尝试使用 requests
    if not PLAYWRIGHT_AVAILABLE:
        print("Playwright 不可用，使用 requests 作为备用方案")
        if REQUESTS_AVAILABLE:
            data = _fetch_with_requests(JSL_URL)
            rows = _extract_rows(data) if data else None
            if rows is not None:
                print(f"获取到 {len(rows)} 条转债数据")
                clean_data = [row.get("cell", {}) for row in rows]
                upsert_bonds(db, clean_data, target_date)
                print("数据入库完成")
                return True
        print("Playwright 和 requests 都不可用，无法抓取数据")
        return False
    
    # 在线程池中运行时，Windows 的 SelectorEventLoop 不支持 create_subprocess_exec
    # 需要切换到 ProactorEventLoop
    import asyncio
    
    if sys.platform == "win32":
        # Windows 需要使用 ProactorEventLoop 才能支持子进程
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    def run_in_event_loop():
        with sync_playwright() as p:
            browser = None
            launch_error = None
            # 尝试多种方式启动浏览器
            for channel in ["chrome", "msedge", None]:
                try:
                    if channel:
                        browser = p.chromium.launch(headless=settings.JSL_HEADLESS, channel=channel)
                    else:
                        browser = p.chromium.launch(headless=settings.JSL_HEADLESS)
                    break  # 启动成功
                except Exception as e:
                    launch_error = str(e)
                    print(f"浏览器启动失败 ({channel or 'chromium默认'}): {e}")
                    continue
            
            # 如果浏览器启动失败，降级到 requests
            if browser is None:
                print(f"所有浏览器启动方式均失败，尝试使用 requests 备用方案...")
                if REQUESTS_AVAILABLE:
                    data = _fetch_with_requests(JSL_URL)
                    rows = _extract_rows(data) if data else None
                    if rows is not None:
                        print(f"通过 requests 获取到 {len(rows)} 条转债数据")
                        clean_data = [row.get("cell", {}) for row in rows]
                        upsert_bonds(db, clean_data, target_date)
                        print("数据入库完成")
                        return True
                print("Requests 备用方案也失败，无法抓取数据")
                return False
                    
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            )
            # 预设全局额外请求头，模拟XHR请求
            try:
                context.set_extra_http_headers(
                    {
                        "x-requested-with": "XMLHttpRequest",
                        "accept": "application/json, text/javascript, */*; q=0.01",
                        "referer": "https://www.jisilu.cn/data/cbnew/",
                    }
                )
            except Exception:
                pass
            cookie_applied = apply_cookie_login(context, settings.JSL_COOKIE)
            page = context.new_page()

            intercepted_data = None

            try:
                logged_in = False
                if cookie_applied:
                    page.goto("https://www.jisilu.cn/", wait_until="domcontentloaded", timeout=60000)
                    logged_in = "login" not in page.url
                if not logged_in:
                    logged_in = login_jsl(page, settings.JSL_USERNAME, settings.JSL_PASSWORD)
                if not logged_in and settings.JSL_MANUAL_LOGIN:
                    page.goto("https://www.jisilu.cn/account/login/", wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(60000)
                    logged_in = "login" not in page.url
                if not logged_in:
                    # 未登录尝试 XHR 获取公开数据
                    intercepted_data = _fetch_json_via_xhr(context, JSL_URL)
                    rows = _extract_rows(intercepted_data) if intercepted_data else None
                    if rows is not None:
                        print(f"获取到 {len(rows)} 条转债数据")
                        if len(rows) <= 30:
                            print("登录失败，数据受限，终止入库")
                            return False
                        clean_data = []
                        for row in rows:
                            cell = row.get("cell", {})
                            clean_data.append(cell)
                        upsert_bonds(db, clean_data, target_date)
                        print("数据入库完成")
                        return True
                    print("登录失败，终止抓取")
                    return False
                print("登录成功")
                # 登录成功：优先 XHR，其次通过页面上下文 fetch 作为回退
                intercepted_data = _fetch_json_via_xhr(context, JSL_URL) or _fetch_json_via_page(page, JSL_URL)

                rows = _extract_rows(intercepted_data) if intercepted_data else None
                if rows is not None:
                    print(f"获取到 {len(rows)} 条转债数据")
                    if len(rows) <= 30:
                        print("疑似未登录导致数据量受限，终止入库")
                        return False
                    
                    # 数据清洗
                    clean_data = []
                    for row in rows:
                        cell = row.get("cell", {})
                        # 将 cell 中的数据提取出来，并处理一些可能的空值或格式问题
                        clean_data.append(cell)
                    
                    # 入库
                    upsert_bonds(db, clean_data, target_date)
                    print("数据入库完成")
                    return True
                else:
                    print("数据格式不符合预期或为空（可能被重定向至登录页或返回 HTML）。")
                    return False

            except Exception as e:
                print(f"抓取过程中发生错误：{e}")
                return False
            finally:
                browser.close()
    
    # 如果当前不在事件循环中，直接执行
    try:
        loop = asyncio.get_running_loop()
        # 如果在运行中的事件循环里，需要在新线程中运行
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_in_event_loop)
            return future.result()
    except RuntimeError:
        # 没有运行中的事件循环，直接执行
        return run_in_event_loop()

def run_jsl_crawler_job():
    from app.db.session import SessionLocal
    db = SessionLocal()
    try:
        fetch_and_save_jsl_data(db)
    finally:
        db.close()

if __name__ == "__main__":
    run_jsl_crawler_job()
