# 全局参数
# 搜索 API
SEARCH_API_URL = "https://api.bilibili.com/x/web-interface/search/type"
# 视频详情 API (用于获取点赞数)
VIDEO_DETAIL_URL = "https://api.bilibili.com/x/web-interface/view"
# 时长限制（秒）
MAX_DURATION_SECONDS = 120
# 搜索结果数量限制 (用于进一步排序)
SEARCH_RESULT_LIMIT = 20

import requests
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor, as_completed

# User-Agent 是必须的，否则 Bilibili 会拒绝请求
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
    "Cookie": "buvid3=infoc;"  # 简单的 cookie 有时能绕过检测
}

def parse_duration(duration_str: str) -> int:
    """
    将时长字符串转换为秒数
    格式通常为 "MM:SS" 或 "HH:MM:SS"
    """
    if not duration_str:
        return 0
    
    parts = duration_str.split(':')
    seconds = 0
    try:
        if len(parts) == 2:
            seconds = int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 3:
            seconds = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    except ValueError:
        pass
    return seconds

def get_video_likes(bvid: str) -> int:
    """
    获取视频的点赞数
    """
    try:
        params = {"bvid": bvid}
        response = requests.get(VIDEO_DETAIL_URL, params=params, headers=HEADERS, timeout=3)
        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 0:
                return data.get("data", {}).get("stat", {}).get("like", 0)
    except Exception:
        pass
    return 0

def search_bilibili(keyword: str) -> str | None:
    """
    根据关键词搜索 Bilibili 视频，返回点赞数最高且时长 <= 2分钟的视频 URL。
    
    Args:
        keyword (str): 搜索关键词
        
    Returns:
        str | None: 视频 URL，如果没有找到结果则返回 None
    """
    if not keyword:
        return None
        
    try:
        # 使用 totalrank (综合排序) 或 click (播放多) 来获取候选
        # Bilibili API 默认 sort 可能是 totalrank
        params = {
            "search_type": "video",
            "keyword": keyword,
            "page_size": SEARCH_RESULT_LIMIT
        }
        
        response = requests.get(SEARCH_API_URL, params=params, headers=HEADERS, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get("code") != 0:
            print(f"Bilibili API Error: {data.get('message')}")
            return None
            
        data_data = data.get("data", {})
        if data_data.get("numResults") == 0:
            return None
            
        result_data = data_data.get("result", [])
        
        if not result_data or not isinstance(result_data, list):
            return None
            
        # 筛选时长符合要求的候选视频
        candidates = []
        for video in result_data:
            duration_str = video.get("duration", "")
            duration_seconds = parse_duration(duration_str)
            
            if duration_seconds <= MAX_DURATION_SECONDS:
                bvid = video.get("bvid")
                arcurl = video.get("arcurl")
                if bvid:
                    candidates.append({
                        "bvid": bvid,
                        "arcurl": arcurl or f"https://www.bilibili.com/video/{bvid}",
                        "likes": 0 # 待获取
                    })
        
        if not candidates:
            return None
            
        # 并发获取点赞数
        # 注意：如果 candidates 太多，可能需要限制并发数或数量
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_video = {executor.submit(get_video_likes, video["bvid"]): video for video in candidates}
            for future in as_completed(future_to_video):
                video = future_to_video[future]
                try:
                    likes = future.result()
                    video["likes"] = likes
                except Exception:
                    video["likes"] = 0
        
        # 按点赞数降序排序
        candidates.sort(key=lambda x: x["likes"], reverse=True)
        
        if candidates:
            best_video = candidates[0]
            print(f"Selected video: {best_video['arcurl']} with {best_video['likes']} likes")
            return best_video['arcurl']
            
        return None
        
    except Exception as e:
        print(f"Search error: {e}")
        return None
