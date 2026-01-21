import argparse
import sys
import os
from src.search import search_bilibili
from src.download import download_video
from src.analyze import analyze_video

# 全局参数
# 用于保存下载的视频文件
# 使用位置: main.py:38 (download_video调用)
OUTPUT_DIR = ".resources_output"

# 用于读取额外的上下文信息（如主角描述、背景描述）
# 使用位置: main.py:48 (analyze_video调用)
RESOURCE_DIR = ".resources"

def main():
    parser = argparse.ArgumentParser(description="根据台词搜索视频并生成提示词")
    parser.add_argument("query", help="想要搜索的台词或关键词")
    args = parser.parse_args()
    
    query = args.query
    print(f"正在搜索: {query} ...")
    
    # 步骤 1: 搜索
    video_url = search_bilibili(query)
    if not video_url:
        print("未找到相关视频。")
        sys.exit(1)
        
    print(f"找到视频: {video_url}")
    
    # 步骤 2: 下载
    print("开始下载视频...")
    video_path = download_video(video_url, OUTPUT_DIR)
    if not video_path:
        print("视频下载失败。")
        sys.exit(1)
        
    print(f"视频已保存至: {video_path}")
    
    # 步骤 3: 分析
    print("正在分析视频并生成提示词...")
    prompt = analyze_video(video_path, RESOURCE_DIR)
    
    print("\n" + "="*20 + " 生成的提示词 " + "="*20)
    print(prompt)
    print("="*56)
    
    # 将提示词保存到文件
    prompt_file = os.path.join(OUTPUT_DIR, f"{os.path.basename(video_path)}.prompt.txt")
    try:
        with open(prompt_file, 'w', encoding='utf-8') as f:
            f.write(prompt)
        print(f"提示词已保存至: {prompt_file}")
    except Exception as e:
        print(f"保存提示词文件失败: {e}")

if __name__ == "__main__":
    main()
