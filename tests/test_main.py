import pytest
from unittest.mock import patch, MagicMock
import sys
from main import main

@pytest.mark.timeout(10)
@patch('main.search_bilibili')
@patch('main.download_video')
@patch('main.analyze_video')
def test_main_flow(mock_analyze, mock_download, mock_search):
    # Setup mocks
    mock_search.return_value = "https://www.bilibili.com/video/BVtest"
    mock_download.return_value = ".resources_output/test.mp4"
    mock_analyze.return_value = "A great prompt."
    
    # Mock sys.argv
    with patch.object(sys, 'argv', ['main.py', 'test query']):
        main()
        
    # Verify calls
    mock_search.assert_called_with('test query')
    mock_download.assert_called()
    mock_analyze.assert_called()
    
@pytest.mark.timeout(10)
@patch('main.search_bilibili')
def test_main_no_results(mock_search):
    mock_search.return_value = None
    
    with patch.object(sys, 'argv', ['main.py', 'test query']):
        with pytest.raises(SystemExit) as e:
            main()
        assert e.value.code == 1
