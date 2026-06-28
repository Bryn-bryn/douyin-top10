import sys
import json
import asyncio
import aiohttp
from urllib.parse import quote

COOKIE_FILE = "/mnt/c/Users/Bryn/Desktop/cookie.txt.txt"

def clean_cookie(raw):
    parts = [p.strip() for p in raw.split(";") if p.strip() and "=" in p.strip()]
    seen = {}
    for p in parts:
        k, v = p.split("=", 1)
        seen[k] = v
    return "; ".join(f"{k}={v}" for k, v in seen.items())

def make_search_url(keyword, offset=0, count=20):
    kw = quote(keyword)
    params = (
        f"device_platform=webapp&aid=6383&channel=channel_pc_web"
        f"&keyword={kw}&search_channel=aweme_general&search_source=normal_search"
        f"&filter_selected=%7B%7D&offset={offset}&count={count}"
        f"&need_filter_settings=1&query_correct_type=1&is_filter_search=0"
        f"&from_group_id=&pc_client_type=1&publish_video_strategy_type=2"
        f"&pc_libra_divert=Windows&version_code=290100&version_name=29.1.0"
        f"&cookie_enabled=true&screen_width=1536&screen_height=864"
        f"&browser_language=zh-CN&browser_platform=Win32&browser_name=Edge"
        f"&browser_version=130.0.0.0&browser_online=true&engine_name=Blink"
        f"&engine_version=130.0.0.0&os_name=Windows&os_version=10"
        f"&cpu_core_num=16&device_memory=32&platform=PC&downlink=10"
        f"&effective_type=4g&round_trip_time=50"
    )
    return f"https://www.douyin.com/aweme/v1/web/general/search/single/?{params}"

def make_detail_url(aweme_id):
    return (
        f"https://www.douyin.com/aweme/v1/web/aweme/detail/"
        f"?aweme_id={aweme_id}&device_platform=webapp&aid=6383"
        f"&pc_client_type=1&publish_video_strategy_type=2"
        f"&pc_libra_divert=Windows&version_code=290100&version_name=29.1.0"
        f"&cookie_enabled=true&screen_width=1536&screen_height=864"
        f"&browser_language=zh-CN&browser_platform=Win32&browser_name=Edge"
        f"&browser_version=130.0.0.0&browser_online=true&engine_name=Blink"
        f"&engine_version=130.0.0.0&os_name=Windows&os_version=10"
        f"&cpu_core_num=16&device_memory=32&platform=PC&downlink=10"
        f"&effective_type=4g&round_trip_time=50"
    )

async def main():
    with open(COOKIE_FILE) as f:
        cookie = clean_cookie(f.read().strip())

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 Edg/130.0.0.0",
        "Referer": "https://www.douyin.com/",
        "Cookie": cookie,
        "Accept": "application/json, text/plain, */*",
    }

    keyword = "世界杯精彩进球"
    all_videos = []

    async with aiohttp.ClientSession(headers=headers) as session:
        # Step 1: Search for videos
        offset = 0
        total_fetched = 0
        max_to_fetch = 50

        while total_fetched < max_to_fetch:
            url = make_search_url(keyword, offset, 20)
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                data = await resp.json()

            items = data.get("data", [])
            if not items:
                break

            for item in items:
                aweme = item.get("aweme_info", item)
                aid = aweme.get("aweme_id", "")
                desc = aweme.get("desc", "")
                stats = aweme.get("statistics", {})
                author = aweme.get("author", {})
                all_videos.append({
                    "aweme_id": aid,
                    "desc": desc,
                    "play_count": int(stats.get("play_count", 0) or 0),
                    "digg_count": int(stats.get("digg_count", 0) or 0),
                    "comment_count": int(stats.get("comment_count", 0) or 0),
                    "nickname": author.get("nickname", ""),
                })

            total_fetched += len(items)
            offset = data.get("cursor", offset + len(items))
            if not data.get("has_more"):
                break

        print(f"搜索到 {len(all_videos)} 个视频，正在获取详细播放量...\n")

        # Step 2: Get play counts for each video via detail API
        sem = asyncio.Semaphore(5)

        async def get_play_count(v):
            if not v["aweme_id"]:
                return v
            async with sem:
                try:
                    url = make_detail_url(v["aweme_id"])
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                        detail = await resp.json()
                    aweme_data = detail.get("aweme_detail", {}) or detail.get("data", {})
                    if isinstance(aweme_data, dict):
                        stats = aweme_data.get("statistics", {})
                        if stats:
                            v["play_count"] = int(stats.get("play_count", 0) or v["play_count"])
                            v["digg_count"] = int(stats.get("digg_count", 0) or v["digg_count"])
                            v["comment_count"] = int(stats.get("comment_count", 0) or v["comment_count"])
                except Exception:
                    pass
                return v

        tasks = [get_play_count(v) for v in all_videos]
        all_videos = await asyncio.gather(*tasks)

    # Sort by play count (or digg_count as fallback)
    all_videos.sort(key=lambda x: (x["play_count"], x["digg_count"]), reverse=True)

    print(f"{'='*70}")
    print(f"  世界杯精彩进球 — 播放量 TOP 10")
    print(f"{'='*70}\n")

    for i, v in enumerate(all_videos[:10], 1):
        desc = (v["desc"] or "(无描述)").replace("\n", " ").replace("\r", " ")[:80]
        plays = v["play_count"] if v["play_count"] > 0 else "N/A"
        diggs = f"{v['digg_count']:,}"
        comments = f"{v['comment_count']:,}"
        print(f"  {i}. 播放: {plays}  | 赞: {diggs}  | 评论: {comments}")
        print(f"     @{v['nickname']}")
        print(f"     {desc}")
        print()

if __name__ == "__main__":
    asyncio.run(main())
