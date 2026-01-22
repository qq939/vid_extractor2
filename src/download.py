import os
import yt_dlp
import imageio_ffmpeg
import shutil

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
        else:
            shutil.rmtree(output_dir)
            os.makedirs(output_dir)
            
        # 获取 ffmpeg 可执行文件路径
        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
        print(f"Using ffmpeg from: {ffmpeg_path}")

        # 策略更新：
        # 1. 既然有了 ffmpeg，我们优先尝试 'bestvideo+bestaudio/best' 并合并为 mp4
        # 2. 如果失败，降级到 'best' (single file)
        # 3. 如果还失败，降级到 'bestvideo' (video only)，至少保证有画面供分析
        
        ydl_opts = {
            'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
            'format': 'bestvideo+bestaudio/best',  # 优先下载最佳音视频并合并
            'merge_output_format': 'mp4',
            'noplaylist': True,
            'ffmpeg_location': ffmpeg_path, # 指定 ffmpeg 路径
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if not info:
                    return None
                return ydl.prepare_filename(info)
        except yt_dlp.utils.DownloadError as e:
            print(f"Preferred format download failed: {e}")
            print("Retrying with video-only fallback...")
            
            # Fallback: 尝试下载仅视频 (bestvideo)，因为 YOLO 分析不需要音频
            try:
                 ydl_opts['format'] = 'bestvideo'
                 # 移除 merge_output_format，因为只有一个流
                 if 'merge_output_format' in ydl_opts:
                     del ydl_opts['merge_output_format']
                     
                 with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    if not info:
                        return None
                    return ydl.prepare_filename(info)
            except yt_dlp.utils.DownloadError as e2:
                 print(f"Fallback download failed: {e2}")
                 return None

    except Exception as e:
        print(f"Download error: {e}")
        return None
