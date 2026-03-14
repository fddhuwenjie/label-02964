import aiohttp
import asyncio
import socket
from typing import List, Dict, Optional
import random
import re
from datetime import datetime, timedelta
from dataclasses import dataclass, field

from .logger import logger


@dataclass
class ScrapeResult:
    """爬取结果"""
    success: bool
    data: List[Dict]
    error_message: str = ""
    source: str = ""
    retry_count: int = 0


@dataclass
class ScrapeStats:
    """爬取统计"""
    total_attempts: int = 0
    successful_attempts: int = 0
    failed_attempts: int = 0
    sources_tried: List[str] = field(default_factory=list)
    last_success_source: str = ""
    last_error: str = ""


def _check_network_available() -> bool:
    """快速检测网络是否可用（纯IP连接，避免DNS阻塞）"""
    # 使用纯IP地址避免DNS解析阻塞（DNS在离线环境可能卡30秒+）
    # 这些是公共DNS服务器IP，只测TCP连通性
    test_targets = [
        ("114.114.114.114", 53),   # 国内公共DNS
        ("223.5.5.5", 53),         # 阿里DNS
        ("8.8.8.8", 53),           # Google DNS
    ]
    for host, port in test_targets:
        try:
            sock = socket.create_connection((host, port), timeout=2)
            sock.close()
            return True
        except (socket.timeout, socket.error, OSError):
            continue
    return False


class LotteryScraper:
    """双色球数据爬虫 - 增强版（多数据源 + 重试机制 + 离线自动降级）"""
    
    MAX_RETRIES = 1       # 每个源只重试1次（共2次尝试）
    RETRY_DELAY = 1       # 重试间隔1秒
    REQUEST_TIMEOUT = 8   # 单次请求总超时
    CONNECT_TIMEOUT = 3   # TCP连接超时
    SOCK_CONNECT_TIMEOUT = 5  # socket连接超时（含SSL握手）
    SOURCE_TIMEOUT = 10   # 单个数据源总超时（包含所有重试）
    
    # 多个User-Agent轮换
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    ]
    
    def __init__(self):
        self._cache: Dict[str, tuple] = {}
        self._last_error: str = ""
        self._stats = ScrapeStats()
    
    def _get_headers(self) -> Dict[str, str]:
        """获取随机请求头"""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "X-Requested-With": "XMLHttpRequest",
        }
    
    @property
    def last_error(self) -> str:
        return self._last_error
    
    @property
    def stats(self) -> ScrapeStats:
        return self._stats
    
    async def fetch_data(self, start_period: int, end_period: int) -> List[Dict]:
        """爬取数据（多数据源 + 重试机制 + 离线自动降级）"""
        logger.info(f"开始爬取数据: {start_period} - {end_period}")
        self._last_error = ""
        self._stats.total_attempts += 1
        
        # 检查缓存
        cache_key = f"{start_period}_{end_period}"
        if cache_key in self._cache:
            cache_time, cache_data = self._cache[cache_key]
            if datetime.now() - cache_time < timedelta(hours=1):
                logger.info(f"使用缓存数据: {len(cache_data)}条")
                return cache_data
        
        total_needed = end_period - start_period + 1
        
        # 快速检测网络连通性（纯IP，不走DNS，最多6秒）
        # 离线/封闭Docker环境直接跳过所有网络源
        network_available = _check_network_available()
        if not network_available:
            logger.warning("检测到网络不可用（离线/封闭环境），直接使用本地生成数据")
            data = generate_sample_data(start_period, total_needed)
            self._cache[cache_key] = (datetime.now(), data)
            self._stats.successful_attempts += 1
            self._stats.last_success_source = "本地生成(离线)"
            self._stats.sources_tried = ["本地生成(离线)"]
            self._last_error = "网络不可用，已使用本地生成数据"
            return data
        
        # 网络可用时，按优先级尝试多数据源
        sources = [
            ("福彩官网", self._fetch_from_cwl_with_retry),
            ("500彩票网", self._fetch_from_500_with_retry),
            ("彩票2元网", self._fetch_from_2yuan_with_retry),
            ("开奖啦", self._fetch_from_kjla_with_retry),
            ("本地生成", lambda count: self._fetch_from_local_generator(count, start_period)),
        ]
        
        self._stats.sources_tried = []
        
        for source_name, fetch_func in sources:
            logger.info(f"尝试数据源: {source_name}")
            self._stats.sources_tried.append(source_name)
            
            try:
                # 给每个数据源加硬超时，防止DNS/SSL等底层阻塞
                result = await asyncio.wait_for(
                    fetch_func(total_needed),
                    timeout=self.SOURCE_TIMEOUT
                )
                
                if result.success and result.data:
                    # 过滤期号范围
                    filtered = [r for r in result.data if start_period <= r['period'] <= end_period]
                    if filtered:
                        self._cache[cache_key] = (datetime.now(), filtered)
                        self._stats.successful_attempts += 1
                        self._stats.last_success_source = source_name
                        logger.info(f"从{source_name}获取成功: {len(filtered)}条")
                        return filtered
                else:
                    logger.warning(f"{source_name}获取失败: {result.error_message}")
                    self._last_error = f"{source_name}: {result.error_message}"
            except asyncio.TimeoutError:
                logger.warning(f"{source_name}超时({self.SOURCE_TIMEOUT}秒)，跳过")
                self._last_error = f"{source_name}: 超时"
            except Exception as e:
                logger.error(f"{source_name}异常: {e}")
                self._last_error = f"{source_name}: {str(e)}"
        
        self._stats.failed_attempts += 1
        self._stats.last_error = self._last_error
        logger.error(f"所有数据源均失败")
        return []
    
    async def _fetch_from_cwl_with_retry(self, count: int) -> ScrapeResult:
        """从福彩官网获取（带重试+硬超时）"""
        last_error = ""

        for retry in range(self.MAX_RETRIES):
            try:
                if retry > 0:
                    delay = self.RETRY_DELAY
                    logger.info(f"第{retry + 1}次重试，等待{delay}秒...")
                    await asyncio.sleep(delay)

                result = await asyncio.wait_for(
                    self._fetch_from_cwl_paginated(count),
                    timeout=self.SOURCE_TIMEOUT
                )
                if result:
                    return ScrapeResult(
                        success=True,
                        data=result,
                        source="福彩官网",
                        retry_count=retry
                    )
                else:
                    last_error = "返回数据为空"
                    
            except asyncio.TimeoutError:
                last_error = f"超时({self.SOURCE_TIMEOUT}秒)"
                logger.warning(f"福彩官网第{retry + 1}次尝试超时")
                break  # 超时直接放弃
            except aiohttp.ClientError as e:
                last_error = f"网络错误: {type(e).__name__} - {str(e)}"
                logger.warning(last_error)
            except Exception as e:
                last_error = f"未知错误: {type(e).__name__} - {str(e)}"
                logger.error(last_error)
        
        return ScrapeResult(
            success=False,
            data=[],
            error_message=f"重试{self.MAX_RETRIES}次后失败: {last_error}",
            source="福彩官网",
            retry_count=self.MAX_RETRIES
        )
    
    async def _fetch_from_backup_with_retry(self, count: int) -> ScrapeResult:
        """从备用源获取（带重试）"""
        last_error = ""
        
        for retry in range(self.MAX_RETRIES):
            try:
                if retry > 0:
                    await asyncio.sleep(self.RETRY_DELAY)
                
                result = await self._fetch_from_backup_sources()
                if result:
                    return ScrapeResult(
                        success=True,
                        data=result,
                        source="备用源",
                        retry_count=retry
                    )
                else:
                    last_error = "返回数据为空"
                    
            except Exception as e:
                last_error = f"{type(e).__name__}: {str(e)}"
                logger.warning(f"备用源第{retry + 1}次尝试失败: {last_error}")
        
        return ScrapeResult(
            success=False,
            data=[],
            error_message=last_error,
            source="备用源",
            retry_count=self.MAX_RETRIES
        )
    
    async def _fetch_from_cwl_paginated(self, count: int = 730) -> List[Dict]:
        """从福彩官网分页获取"""
        results = []
        page_size = 100
        pages = (count + page_size - 1) // page_size
        
        url = "http://www.cwl.gov.cn/cwl_admin/kjxx/findDrawNotice"
        
        headers = {
            **self._get_headers(),
            "Host": "www.cwl.gov.cn",
            "Referer": "http://www.cwl.gov.cn/kjxx/ssq/kjgg/",
        }
        
        connector = aiohttp.TCPConnector(ssl=False, limit=5)
        timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT, connect=self.CONNECT_TIMEOUT, sock_connect=self.SOCK_CONNECT_TIMEOUT, sock_read=self.REQUEST_TIMEOUT)

        async with aiohttp.ClientSession(connector=connector, headers=headers, timeout=timeout) as session:
            for page in range(pages):
                try:
                    params = {
                        "name": "ssq",
                        "pageNo": page + 1,
                        "pageSize": page_size,
                        "systemType": "PC"
                    }
                    
                    async with session.get(url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            if data.get("state") == 0 and data.get("result"):
                                page_results = self._parse_cwl_response(data["result"])
                                results.extend(page_results)
                                logger.info(f"第{page + 1}/{pages}页: {len(page_results)}条")
                            else:
                                error_msg = data.get('message', '未知错误')
                                logger.warning(f"第{page + 1}页API返回异常: {error_msg}")
                                break  # API格式异常，不再继续
                        elif response.status == 403:
                            logger.error(f"第{page + 1}页被拒绝访问(403)，可能触发反爬")
                            break
                        elif response.status == 429:
                            logger.warning(f"请求过于频繁(429)，等待后重试")
                            await asyncio.sleep(3)
                        else:
                            logger.warning(f"第{page + 1}页HTTP错误: {response.status}")
                            break  # 其他HTTP错误（404等），快速退出
                    
                    if page < pages - 1:
                        await asyncio.sleep(0.5)
                        
                except asyncio.TimeoutError:
                    logger.error(f"第{page + 1}页请求超时")
                    continue
                
                if len(results) >= count:
                    break
        
        return results
    
    def _parse_cwl_response(self, items: List[Dict]) -> List[Dict]:
        """解析福彩官网响应"""
        results = []
        for item in items:
            try:
                period = int(item.get("code", "0"))
                red_str = item.get("red", "")
                blue_str = item.get("blue", "")
                
                if not red_str or not blue_str:
                    continue
                
                red_balls = [int(x.strip()) for x in red_str.split(",") if x.strip()]
                blue_ball = int(blue_str.strip())
                
                if len(red_balls) != 6:
                    continue
                if not all(1 <= b <= 33 for b in red_balls):
                    continue
                if not 1 <= blue_ball <= 16:
                    continue
                
                results.append({
                    "period": period,
                    "red_balls": sorted(red_balls),
                    "blue_ball": blue_ball,
                    "draw_date": item.get("date", "")
                })
            except (ValueError, KeyError, TypeError):
                continue
        
        return results
    
    async def _fetch_from_backup_sources(self) -> List[Dict]:
        """从备用源获取"""
        connector = aiohttp.TCPConnector(ssl=False)
        timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT, connect=self.CONNECT_TIMEOUT, sock_connect=self.SOCK_CONNECT_TIMEOUT, sock_read=self.REQUEST_TIMEOUT)
        
        async with aiohttp.ClientSession(connector=connector, headers=self._get_headers(), timeout=timeout) as session:
            backup_urls = [
                "https://api.jisuapi.com/caipiao/history",
            ]
            
            for url in backup_urls:
                try:
                    async with session.get(url) as response:
                        if response.status == 200:
                            import json
                            text = await response.text()
                            data = json.loads(text)
                            parsed = self._parse_generic_response(data)
                            if parsed:
                                return parsed
                except Exception as e:
                    logger.warning(f"备用源 {url}: {e}")
        
        return []
    
    async def _fetch_from_500_with_retry(self, count: int) -> ScrapeResult:
        """从500彩票网获取（带重试+硬超时）"""
        last_error = ""
        
        for retry in range(self.MAX_RETRIES):
            try:
                if retry > 0:
                    await asyncio.sleep(self.RETRY_DELAY * retry)
                
                # 在独立线程中运行，确保超时可以强制生效
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, self._fetch_from_500_sync, count),
                    timeout=self.SOURCE_TIMEOUT
                )
                if result:
                    return ScrapeResult(success=True, data=result, source="500彩票网", retry_count=retry)
                else:
                    last_error = "返回数据为空"
            except asyncio.TimeoutError:
                last_error = f"超时({self.SOURCE_TIMEOUT}秒)"
                logger.warning(f"500彩票网第{retry + 1}次尝试超时")
                break  # 超时直接放弃，不再重试
            except Exception as e:
                last_error = f"{type(e).__name__}: {str(e)}"
                logger.warning(f"500彩票网第{retry + 1}次尝试失败: {last_error}")
        
        return ScrapeResult(success=False, data=[], error_message=last_error, source="500彩票网", retry_count=self.MAX_RETRIES)
    
    def _fetch_from_500_sync(self, count: int) -> List[Dict]:
        """500彩票网同步版本（在线程池中运行，支持硬超时）"""
        import urllib.request
        import ssl
        
        results = []
        url = f"https://datachart.500.com/ssq/history/newinc/history.php?limit={min(count, 200)}&sort=0"
        
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            req = urllib.request.Request(url, headers=self._get_headers())
            with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT, context=ctx) as response:
                if response.status == 200:
                    html = response.read().decode('utf-8', errors='ignore')
                    results = self._parse_500_html(html)
        except Exception as e:
            logger.warning(f"500彩票网同步请求失败: {e}")
        
        return results
    
    async def _fetch_from_500(self, count: int) -> List[Dict]:
        """从500彩票网获取数据"""
        results = []
        url = "https://datachart.500.com/ssq/history/newinc/history.php"
        
        connector = aiohttp.TCPConnector(ssl=False)
        timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT, connect=self.CONNECT_TIMEOUT, sock_connect=self.SOCK_CONNECT_TIMEOUT, sock_read=self.REQUEST_TIMEOUT)
        
        try:
            async with aiohttp.ClientSession(connector=connector, headers=self._get_headers(), timeout=timeout) as session:
                params = {"limit": min(count, 200), "sort": 0}
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        html = await response.text()
                        results = self._parse_500_html(html)
        except Exception as e:
            logger.warning(f"500彩票网请求失败: {e}")
        
        return results
    
    def _parse_500_html(self, html: str) -> List[Dict]:
        """解析500彩票网HTML"""
        results = []
        try:
            # 简单正则解析
            pattern = r'<tr[^>]*>.*?<td[^>]*>(\d+)</td>.*?<td[^>]*class="red"[^>]*>(\d+)</td>.*?<td[^>]*class="red"[^>]*>(\d+)</td>.*?<td[^>]*class="red"[^>]*>(\d+)</td>.*?<td[^>]*class="red"[^>]*>(\d+)</td>.*?<td[^>]*class="red"[^>]*>(\d+)</td>.*?<td[^>]*class="red"[^>]*>(\d+)</td>.*?<td[^>]*class="blue"[^>]*>(\d+)</td>'
            matches = re.findall(pattern, html, re.DOTALL)
            
            for match in matches:
                try:
                    period = int(match[0])
                    red_balls = sorted([int(match[i]) for i in range(1, 7)])
                    blue_ball = int(match[7])
                    
                    if len(red_balls) == 6 and all(1 <= b <= 33 for b in red_balls) and 1 <= blue_ball <= 16:
                        results.append({
                            "period": period,
                            "red_balls": red_balls,
                            "blue_ball": blue_ball,
                            "draw_date": ""
                        })
                except (ValueError, IndexError):
                    continue
        except Exception as e:
            logger.warning(f"解析500彩票网HTML失败: {e}")
        
        return results
    
    async def _fetch_from_2yuan_with_retry(self, count: int) -> ScrapeResult:
        """从彩票2元网获取（带重试+硬超时）"""
        last_error = ""

        for retry in range(self.MAX_RETRIES):
            try:
                if retry > 0:
                    await asyncio.sleep(self.RETRY_DELAY * retry)

                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, self._fetch_from_2yuan_sync, count),
                    timeout=self.SOURCE_TIMEOUT
                )
                if result:
                    return ScrapeResult(success=True, data=result, source="彩票2元网", retry_count=retry)
                else:
                    last_error = "返回数据为空"
            except asyncio.TimeoutError:
                last_error = f"超时({self.SOURCE_TIMEOUT}秒)"
                logger.warning(f"彩票2元网第{retry + 1}次尝试超时")
                break
            except Exception as e:
                last_error = f"{type(e).__name__}: {str(e)}"
                logger.warning(f"彩票2元网第{retry + 1}次尝试失败: {last_error}")

        return ScrapeResult(success=False, data=[], error_message=last_error, source="彩票2元网", retry_count=self.MAX_RETRIES)
    
    def _fetch_from_2yuan_sync(self, count: int) -> List[Dict]:
        """彩票2元网同步版本"""
        import urllib.request
        import ssl
        
        results = []
        url = "https://www.2yuan.cn/ssq/kjjg.html"
        
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            req = urllib.request.Request(url, headers=self._get_headers())
            with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT, context=ctx) as response:
                if response.status == 200:
                    html = response.read().decode('utf-8', errors='ignore')
                    results = self._parse_2yuan_html(html)
        except Exception as e:
            logger.warning(f"彩票2元网同步请求失败: {e}")
        
        return results
    
    async def _fetch_from_2yuan(self, count: int) -> List[Dict]:
        """从彩票2元网获取数据"""
        results = []
        url = "https://www.2yuan.cn/ssq/kjjg.html"
        
        connector = aiohttp.TCPConnector(ssl=False)
        timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT, connect=self.CONNECT_TIMEOUT, sock_connect=self.SOCK_CONNECT_TIMEOUT, sock_read=self.REQUEST_TIMEOUT)
        
        try:
            async with aiohttp.ClientSession(connector=connector, headers=self._get_headers(), timeout=timeout) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        results = self._parse_2yuan_html(html)
        except Exception as e:
            logger.warning(f"彩票2元网请求失败: {e}")
        
        return results
    
    def _parse_2yuan_html(self, html: str) -> List[Dict]:
        """解析彩票2元网HTML"""
        results = []
        try:
            # 简单正则解析期号和号码
            pattern = r'(\d{7})[^\d]*?(\d{2})[^\d]+(\d{2})[^\d]+(\d{2})[^\d]+(\d{2})[^\d]+(\d{2})[^\d]+(\d{2})[^\d]+(\d{2})'
            matches = re.findall(pattern, html)
            
            for match in matches[:100]:
                try:
                    period = int(match[0])
                    red_balls = sorted([int(match[i]) for i in range(1, 7)])
                    blue_ball = int(match[7])
                    
                    if len(red_balls) == 6 and all(1 <= b <= 33 for b in red_balls) and 1 <= blue_ball <= 16:
                        results.append({
                            "period": period,
                            "red_balls": red_balls,
                            "blue_ball": blue_ball,
                            "draw_date": ""
                        })
                except (ValueError, IndexError):
                    continue
        except Exception as e:
            logger.warning(f"解析彩票2元网HTML失败: {e}")
        
        return results
    
    async def _fetch_from_kjla_with_retry(self, count: int) -> ScrapeResult:
        """从开奖啦获取（带重试+硬超时）"""
        last_error = ""

        for retry in range(self.MAX_RETRIES):
            try:
                if retry > 0:
                    await asyncio.sleep(self.RETRY_DELAY * retry)

                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, self._fetch_from_kjla_sync, count),
                    timeout=self.SOURCE_TIMEOUT
                )
                if result:
                    return ScrapeResult(success=True, data=result, source="开奖啦", retry_count=retry)
                else:
                    last_error = "返回数据为空"
            except asyncio.TimeoutError:
                last_error = f"超时({self.SOURCE_TIMEOUT}秒)"
                logger.warning(f"开奖啦第{retry + 1}次尝试超时")
                break
            except Exception as e:
                last_error = f"{type(e).__name__}: {str(e)}"
                logger.warning(f"开奖啦第{retry + 1}次尝试失败: {last_error}")

        return ScrapeResult(success=False, data=[], error_message=last_error, source="开奖啦", retry_count=self.MAX_RETRIES)
    
    def _fetch_from_kjla_sync(self, count: int) -> List[Dict]:
        """开奖啦同步版本"""
        import urllib.request
        import ssl
        
        results = []
        url = "https://www.kjla.com/ssq/history"
        
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            req = urllib.request.Request(url, headers=self._get_headers())
            with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT, context=ctx) as response:
                if response.status == 200:
                    html = response.read().decode('utf-8', errors='ignore')
                    pattern = r'(\d{7})[^\d]*?(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})'
                    matches = re.findall(pattern, html)
                    
                    for match in matches[:count]:
                        try:
                            period = int(match[0])
                            red_balls = sorted([int(match[i]) for i in range(1, 7)])
                            blue_ball = int(match[7])
                            
                            if len(red_balls) == 6 and all(1 <= b <= 33 for b in red_balls) and 1 <= blue_ball <= 16:
                                results.append({
                                    "period": period,
                                    "red_balls": red_balls,
                                    "blue_ball": blue_ball,
                                    "draw_date": ""
                                })
                        except (ValueError, IndexError):
                            continue
        except Exception as e:
            logger.warning(f"开奖啦同步请求失败: {e}")
        
        return results
    
    async def _fetch_from_kjla(self, count: int) -> List[Dict]:
        """从开奖啦获取数据"""
        results = []
        url = "https://www.kjla.com/ssq/history"
        
        connector = aiohttp.TCPConnector(ssl=False)
        timeout = aiohttp.ClientTimeout(total=self.REQUEST_TIMEOUT, connect=self.CONNECT_TIMEOUT, sock_connect=self.SOCK_CONNECT_TIMEOUT, sock_read=self.REQUEST_TIMEOUT)
        
        try:
            async with aiohttp.ClientSession(connector=connector, headers=self._get_headers(), timeout=timeout) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        html = await response.text()
                        pattern = r'(\d{7})[^\d]*?(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})[^\d]+(\d{1,2})'
                        matches = re.findall(pattern, html)
                        
                        for match in matches[:count]:
                            try:
                                period = int(match[0])
                                red_balls = sorted([int(match[i]) for i in range(1, 7)])
                                blue_ball = int(match[7])
                                
                                if len(red_balls) == 6 and all(1 <= b <= 33 for b in red_balls) and 1 <= blue_ball <= 16:
                                    results.append({
                                        "period": period,
                                        "red_balls": red_balls,
                                        "blue_ball": blue_ball,
                                        "draw_date": ""
                                    })
                            except (ValueError, IndexError):
                                continue
        except Exception as e:
            logger.warning(f"开奖啦请求失败: {e}")
        
        return results
    
    async def _fetch_from_local_generator(self, count: int, start_period: int = 2024001) -> ScrapeResult:
        """本地生成数据（最后备选）"""
        logger.info(f"使用本地生成数据: {count}条, 起始期号{start_period}")
        data = generate_sample_data(start_period, count)
        return ScrapeResult(
            success=True,
            data=data,
            source="本地生成",
            error_message="网络数据源不可用，已使用本地生成数据"
        )
    
    def _parse_generic_response(self, data: dict) -> List[Dict]:
        """解析通用响应"""
        results = []
        
        items = data if isinstance(data, list) else (
            data.get("result") or data.get("data") or data.get("list")
        )
        
        if not items or not isinstance(items, list):
            return results
        
        for item in items:
            try:
                period = item.get("code") or item.get("expect") or item.get("period")
                if period:
                    period = int(str(period).replace("-", ""))
                else:
                    continue
                
                red_balls = None
                if "red" in item:
                    red_str = item["red"]
                    if isinstance(red_str, str):
                        red_balls = [int(x) for x in red_str.replace(" ", ",").split(",") if x.strip()]
                    elif isinstance(red_str, list):
                        red_balls = [int(x) for x in red_str]
                
                blue_ball = item.get("blue")
                if blue_ball:
                    blue_ball = int(blue_ball)
                
                if red_balls and blue_ball and len(red_balls) == 6:
                    if all(1 <= b <= 33 for b in red_balls) and 1 <= blue_ball <= 16:
                        results.append({
                            "period": period,
                            "red_balls": sorted(red_balls),
                            "blue_ball": blue_ball,
                            "draw_date": item.get("date", "")
                        })
            except (ValueError, KeyError, TypeError):
                continue
        
        return results
    
    def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        logger.info("爬虫缓存已清空")


def generate_sample_data(start_period: int, count: int = 700) -> List[Dict]:
    """生成示例数据"""
    logger.info(f"生成示例数据: {count}条")
    
    results = []
    red_weights = {i: 1.0 + random.uniform(-0.3, 0.3) for i in range(1, 34)}
    blue_weights = {i: 1.0 + random.uniform(-0.2, 0.2) for i in range(1, 17)}
    
    base_date = datetime(2024, 1, 2)
    draw_days = [0, 2, 5]
    
    for i in range(count):
        period = start_period + i
        
        red_pool = list(range(1, 34))
        red_balls = []
        for _ in range(6):
            weights = [red_weights[b] for b in red_pool]
            total = sum(weights)
            r = random.uniform(0, total)
            cumsum = 0
            for idx, w in enumerate(weights):
                cumsum += w
                if r <= cumsum:
                    selected = red_pool.pop(idx)
                    red_balls.append(selected)
                    break
        
        blue_pool = list(range(1, 17))
        weights = [blue_weights[b] for b in blue_pool]
        total = sum(weights)
        r = random.uniform(0, total)
        cumsum = 0
        blue_ball = 1
        for idx, w in enumerate(weights):
            cumsum += w
            if r <= cumsum:
                blue_ball = blue_pool[idx]
                break
        
        weeks = i // 3
        day_in_week = i % 3
        draw_date = base_date + timedelta(days=weeks * 7 + draw_days[day_in_week])
        
        results.append({
            "period": period,
            "red_balls": sorted(red_balls),
            "blue_ball": blue_ball,
            "draw_date": draw_date.strftime("%Y-%m-%d")
        })
    
    return results


def get_default_700_data() -> List[Dict]:
    """获取默认700组数据"""
    return generate_sample_data(2022001, 700)
