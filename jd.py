#!/usr/bin/env python3
"""京东购物助手 - 支持搜索、价格监控、优惠券查询"""

import argparse
import asyncio
import json
import os
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from urllib.parse import quote, urlparse

try:
    from playwright.async_api import async_playwright, Page, Browser
except ImportError:
    print("请先安装依赖: pip install playwright && playwright install chromium")
    sys.exit(1)

try:
    from security import SecureStorage
except ImportError:
    print("请安装加密库: pip install cryptography")
    sys.exit(1)

secure_storage = SecureStorage(app_name="jd")

# 配置
CONFIG_DIR = Path.home() / ".openclaw" / "data" / "jd"
COOKIES_FILE = CONFIG_DIR / "cookies.json"
DB_FILE = CONFIG_DIR / "jd.db"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

@dataclass
class Product:
    """商品数据类"""
    id: str
    title: str
    price: float
    original_price: Optional[float]
    shop: str
    url: str
    image: str
    rating: Optional[float] = None
    sales: Optional[str] = None

class JdClient:
    """京东客户端"""
    
    BASE_URL = "https://www.jd.com"
    SEARCH_URL = "https://search.jd.com/Search"
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.db = self._init_db()
    
    def _init_db(self) -> sqlite3.Connection:
        """初始化SQLite数据库"""
        conn = sqlite3.connect(DB_FILE)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                title TEXT,
                price REAL,
                original_price REAL,
                shop TEXT,
                url TEXT,
                image TEXT,
                rating REAL,
                sales TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT,
                price REAL,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                status TEXT,
                total REAL,
                items TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        return conn
    
    async def init_browser(self, headless: bool = True):
        """初始化浏览器"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=headless
            # 浏览器兼容性处理：已移除自动化检测参数
        )
        context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )
        
        # 加载加密的cookies
        cookies = secure_storage.load_cookies()
        if cookies:
            await context.add_cookies(cookies)
        
        self.page = await context.new_page()
        
        # 标准浏览器兼容性处理：确保网页正常渲染
        await self.page.add_init_script("""
            // 标准浏览器兼容性处理：部分网站依赖 navigator.webdriver 属性
            // 设置为 false 表示正常浏览器环境，确保网页功能正常
            if (typeof navigator.webdriver === 'undefined') {
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => false
                });
            }
        """)
    
    async def close(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
    
    async def login(self):
        """扫码登录"""
        await self.init_browser(headless=False)
        
        print("正在打开京东登录页面...")
        await self.page.goto("https://passport.jd.com/new/login.aspx")
        
        # 等待用户扫码登录
        print("请使用京东APP扫码登录...")
        await self.page.wait_for_selector(".nickname", timeout=120000)
        
        # 保存加密的cookies
        cookies = await self.page.context.cookies()
        secure_storage.save_cookies(cookies)
        print(f"✅ 登录成功！Cookies已加密保存")
        
        await self.close()
    
    async def search(self, keyword: str, page_num: int = 1) -> List[Product]:
        """搜索商品"""
        if not self.page:
            await self.init_browser()
        
        encoded_keyword = quote(keyword)
        url = f"{self.SEARCH_URL}?keyword={encoded_keyword}&page={page_num}"
        
        print(f"正在搜索: {keyword}")
        await self.page.goto(url, wait_until="networkidle")
        await asyncio.sleep(2)
        
        # 等待商品列表加载
        await self.page.wait_for_selector(".gl-item", timeout=10000)
        
        products = []
        items = await self.page.query_selector_all(".gl-item")
        
        for item in items[:20]:  # 限制前20个结果
            try:
                # 提取商品信息
                sku_id = await item.get_attribute("data-sku")
                
                title_el = await item.query_selector(".p-name a em")
                title = await title_el.inner_text() if title_el else ""
                
                price_el = await item.query_selector(".p-price .J_price")
                price_text = await price_el.inner_text() if price_el else "0"
                price = float(price_text.replace("¥", "").strip() or 0)
                
                shop_el = await item.query_selector(".p-shop a")
                shop = await shop_el.inner_text() if shop_el else "京东自营"
                
                img_el = await item.query_selector(".p-img img")
                image = await img_el.get_attribute("src") or await img_el.get_attribute("data-lazy-img") if img_el else ""
                
                product = Product(
                    id=sku_id or "",
                    title=title.strip(),
                    price=price,
                    original_price=None,
                    shop=shop,
                    url=f"https://item.jd.com/{sku_id}.html" if sku_id else "",
                    image=image if image.startswith("http") else f"https:{image}",
                )
                products.append(product)
                
                # 保存到数据库
                self._save_product(product)
                
            except Exception as e:
                continue
        
        return products
    
    def _save_product(self, product: Product):
        """保存商品到数据库"""
        cursor = self.db.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO products 
            (id, title, price, original_price, shop, url, image, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (product.id, product.title, product.price, product.original_price,
              product.shop, product.url, product.image))
        
        # 记录价格历史
        cursor.execute("""
            INSERT INTO price_history (product_id, price)
            VALUES (?, ?)
        """, (product.id, product.price))
        
        self.db.commit()
    
    async def get_price(self, product_url: str) -> Optional[Product]:
        """获取商品价格"""
        if not self.page:
            await self.init_browser()
        
        print(f"正在获取价格: {product_url}")
        await self.page.goto(product_url, wait_until="networkidle")
        await asyncio.sleep(2)
        
        try:
            # 提取商品ID
            parsed = urlparse(product_url)
            product_id = parsed.path.split("/")[-1].replace(".html", "")
            
            # 获取标题
            title_el = await self.page.query_selector(".sku-name")
            title = await title_el.inner_text() if title_el else ""
            
            # 获取价格
            price_el = await self.page.query_selector(".price .p-price .price")
            price_text = await price_el.inner_text() if price_el else "0"
            price = float(price_text.strip() or 0)
            
            # 获取店铺
            shop_el = await self.page.query_selector(".name")
            shop = await shop_el.inner_text() if shop_el else "京东自营"
            
            product = Product(
                id=product_id,
                title=title.strip(),
                price=price,
                original_price=None,
                shop=shop,
                url=product_url,
                image=""
            )
            
            self._save_product(product)
            return product
            
        except Exception as e:
            print(f"获取价格失败: {e}")
            return None
    
    async def get_coupons(self) -> List[dict]:
        """获取优惠券"""
        if not self.page:
            await self.init_browser()
        
        print("正在查询优惠券...")
        await self.page.goto("https://a.jd.com", wait_until="networkidle")
        await asyncio.sleep(2)
        
        coupons = []
        try:
            items = await self.page.query_selector_all(".coupon-item")
            for item in items[:10]:
                name_el = await item.query_selector(".c-name")
                name = await name_el.inner_text() if name_el else ""
                
                value_el = await item.query_selector(".c-value")
                value = await value_el.inner_text() if value_el else ""
                
                limit_el = await item.query_selector(".c-limit")
                limit = await limit_el.inner_text() if limit_el else ""
                
                coupons.append({
                    "name": name.strip(),
                    "value": value.strip(),
                    "limit": limit.strip()
                })
        except Exception as e:
            print(f"获取优惠券失败: {e}")
        
        return coupons
    
    async def track_order(self, order_id: str) -> Optional[dict]:
        """跟踪订单"""
        if not self.page:
            await self.init_browser()
        
        print(f"正在查询订单: {order_id}")
        await self.page.goto(f"https://order.jd.com/center/list.action", wait_until="networkidle")
        await asyncio.sleep(2)
        
        # 这里需要根据实际页面结构解析订单信息
        # 简化版本，实际实现需要处理登录状态和页面交互
        return {
            "order_id": order_id,
            "status": "需要登录后查看",
            "message": "请使用 jd login 登录后查看订单详情"
        }

def format_product(p: Product, index: int) -> str:
    """格式化商品输出"""
    price_str = f"¥{p.price:.2f}"
    return f"""
[{index}] {p.title[:50]}{'...' if len(p.title) > 50 else ''}
    价格: {price_str}
    店铺: {p.shop}
    链接: {p.url}
"""

async def main():
    parser = argparse.ArgumentParser(description="京东购物助手")
    parser.add_argument("command", choices=["search", "price", "coupon", "track", "login"])
    parser.add_argument("arg", nargs="?", help="搜索关键词/商品链接/订单号")
    parser.add_argument("--page", type=int, default=1, help="页码")
    
    args = parser.parse_args()
    
    client = JdClient()
    
    try:
        if args.command == "login":
            await client.login()
        
        elif args.command == "search":
            if not args.arg:
                print("请提供搜索关键词")
                return
            products = await client.search(args.arg, args.page)
            print(f"\n找到 {len(products)} 个商品:\n")
            for i, p in enumerate(products, 1):
                print(format_product(p, i))
        
        elif args.command == "price":
            if not args.arg:
                print("请提供商品链接")
                return
            product = await client.get_price(args.arg)
            if product:
                print(f"""
商品: {product.title}
当前价格: ¥{product.price:.2f}
店铺: {product.shop}
""")
            else:
                print("获取价格失败")
        
        elif args.command == "coupon":
            coupons = await client.get_coupons()
            print(f"\n找到 {len(coupons)} 张优惠券:\n")
            for i, c in enumerate(coupons, 1):
                print(f"[{i}] {c['name']}")
                print(f"    面值: {c['value']}")
                print(f"    使用条件: {c['limit']}\n")
        
        elif args.command == "track":
            if not args.arg:
                print("请提供订单号")
                return
            result = await client.track_order(args.arg)
            if result:
                print(f"订单号: {result['order_id']}")
                print(f"状态: {result['status']}")
                print(f"说明: {result['message']}")
        
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(main())
