import requests
from urllib.parse import quote

# 全局参数
SEARCH_API_URL = "https://api.bilibili.com/x/web-interface/search/type"
# User-Agent 是必须的，否则 Bilibili 会拒绝请求
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com/",
    "Cookie": "buvid3=infoc;"  # 简单的 cookie 有时能绕过检测
}

def search_bilibili(keyword: str) -> str | None:
    """
    根据关键词搜索 Bilibili 视频，返回第一个视频的 URL。
    
    Args:
        keyword (str): 搜索关键词
        
    Returns:
        str | None: 视频 URL，如果没有找到结果则返回 None
    """
    if not keyword:
        return None
        
    try:
        params = {
            "search_type": "video",
            "keyword": keyword
        }
        
        response = requests.get(SEARCH_API_URL, params=params, headers=HEADERS, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        
        # 检查响应状态
        if data.get("code") != 0:
            print(f"Bilibili API Error: {data.get('message')}")
            return None
            
        data_data = data.get("data", {})
        if data_data.get("numResults") == 0:
            return None
            
        result_data = data_data.get("result", [])
        
        # result 可能是 None 或者 空列表
        if not result_data or not isinstance(result_data, list):
            return None
            
        # 获取第一个视频
        first_video = result_data[0]
        # Bilibili API 返回的 arcurl 通常是 http://www.bilibili.com/video/av... 或者是 bvid
        # 这里我们优先构造 https://www.bilibili.com/video/{bvid}
        bvid = first_video.get("bvid")
        if bvid:
            return f"https://www.bilibili.com/video/{bvid}"
            
        arcurl = first_video.get("arcurl")
        if arcurl:
            return arcurl
            
        return None
        
    except Exception as e:
        print(f"Search error: {e}")
        return None
