import pytest
import uuid
from src.search import search_bilibili

@pytest.mark.timeout(10)
def test_search_bilibili_success():
    # 搜索一个肯定存在的视频，例如官方的视频
    keyword = "【哔哩哔哩2024拜年纪】"
    url = search_bilibili(keyword)
    
    assert url is not None
    assert "bilibili.com" in url
