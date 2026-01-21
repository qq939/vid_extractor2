import pytest
from unittest.mock import patch, MagicMock
import os
from src.download import download_video

@pytest.mark.timeout(10)
@patch('src.download.yt_dlp.YoutubeDL')
def test_download_video_success(mock_ydl_class):
    # Setup mock
    mock_ydl_instance = mock_ydl_class.return_value
    mock_ydl_instance.__enter__.return_value = mock_ydl_instance
    mock_ydl_instance.extract_info.return_value = {"title": "test_video", "ext": "mp4"}
    
    url = "https://www.bilibili.com/video/BV1xx411c7mD"
    output_dir = ".resources_output"
    
    # Run function
    result = download_video(url, output_dir)
    
    # Assertions
    assert result is not None
    # Check if output directory is created (mocked or real)
    # Since we mocked yt_dlp, the file won't be created, but we check if the function returns the expected path
    # The function should probably return the path to the downloaded file.
    
    mock_ydl_class.assert_called_once()
    # Check call args for output template
    call_args = mock_ydl_class.call_args[0][0]
    assert 'outtmpl' in call_args
    assert output_dir in call_args['outtmpl']
    
    mock_ydl_instance.extract_info.assert_called_once_with(url, download=True)
    mock_ydl_instance.prepare_filename.assert_called_once()
