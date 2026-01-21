import os
import yt_dlp

def download_video(url: str, output_dir: str) -> str | None:
    """
    下载视频到指定目录
    
    Args:
        url (str): 视频 URL
        output_dir (str): 输出目录
        
    Returns:
        str | None: 下载文件的路径，失败返回 None
    """
    if not url or not output_dir:
        return None
        
    try:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        ydl_opts = {
            'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
            'format': 'best',  # 下载最佳质量
            'noplaylist': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # extract_info with download=True downloads the video
            # But usually we use download([url])
            # extract_info returns dict with info
            info = ydl.extract_info(url, download=True)
            if not info:
                return None
                
            # Construct filename
            filename = ydl.prepare_filename(info)
            return filename
            
    except Exception as e:
        print(f"Download error: {e}")
        return None
