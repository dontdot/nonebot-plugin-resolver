"""
Playwright 抖音视频解析模块
用于在官方 API 和第三方 API 都失败时，通过真实浏览器兜底解析
"""
import asyncio
from typing import Optional

from nonebot import logger


async def parse_douyin_with_playwright(
    dou_url: str,
    headless: bool = False,
    timeout: int = 30
) -> Optional[dict]:
    """
    使用 Playwright 解析抖音视频
    :param dou_url: 抖音视频页面完整 URL
    :param headless: 是否无头模式（默认有头更稳定）
    :param timeout: 超时时间（秒）
    :return: aweme_detail 数据字典，失败返回 None
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        logger.error("[Playwright] 未安装 playwright，请运行: pip install playwright && playwright install chromium")
        return None

    video_data = {}

    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=headless)
        except Exception as e:
            logger.error(f"[Playwright] 启动浏览器失败: {e}")
            return None

        try:
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN"
            )
            page = await context.new_page()

            # 拦截 aweme/detail API 响应
            async def handle_response(response):
                if "/aweme/v1/web/aweme/detail/" in response.url:
                    try:
                        data = await response.json()
                        nonlocal video_data
                        video_data = data.get("aweme_detail", {})
                        logger.info("[Playwright] 成功拦截到视频数据")
                    except Exception as e:
                        logger.warning(f"[Playwright] 解析响应失败: {e}")

            page.on("response", handle_response)

            # 访问视频页面
            logger.info(f"[Playwright] 正在访问: {dou_url}")
            await page.goto(dou_url, wait_until="domcontentloaded", timeout=timeout * 1000)

            # 等待 API 请求完成（最多等待 5 秒）
            await page.wait_for_timeout(5000)

        except Exception as e:
            logger.error(f"[Playwright] 页面加载失败: {e}")
        finally:
            await browser.close()

    return video_data if video_data else None
