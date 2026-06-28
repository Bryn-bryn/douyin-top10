import sys
import json
import asyncio

sys.path.insert(0, "/tmp/opencode/f2")

from f2.apps.douyin.crawler import DouyinCrawler
from f2.apps.douyin.model import PostSearch
from f2.apps.douyin.api import DouyinAPIEndpoints as dyendpoint
from f2.apps.douyin.utils import ClientConfManager
from f2.utils.conf_manager import ConfigManager
from f2.utils.utils import get_resource_path
import f2

COOKIE_FILE = "/mnt/c/Users/Bryn/Desktop/cookie.txt.txt"

async def main():
    with open(COOKIE_FILE, "r") as f:
        cookie = f.read().strip()

    kwargs = {
        "headers": {
            "User-Agent": ClientConfManager.user_agent(),
            "Referer": ClientConfManager.referer(),
        },
        "proxies": {"http://": None, "https://": None},
        "cookie": cookie,
        "timeout": 10,
        "max_retries": 3,
        "max_connections": 5,
    }

    async with DouyinCrawler(kwargs) as crawler:
        params = PostSearch(
            keyword="世界杯精彩进球",
            filter_selected="{}",
            search_id="",
            offset=0,
            count=10,
            from_group_id="",
        )

        endpoint = crawler.bogus_manager.model_2_endpoint(
            crawler.headers.get("User-Agent"),
            dyendpoint.POST_SEARCH,
            params.model_dump(),
        )
        data = await crawler._fetch_get_json(endpoint)
        print(json.dumps(data, ensure_ascii=False, indent=2)[:5000])

if __name__ == "__main__":
    asyncio.run(main())
