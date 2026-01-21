import pytest
from unittest.mock import patch, MagicMock
from src.analyze import analyze_video

@pytest.mark.timeout(20)
@patch('src.analyze.YOLO')
@patch('src.analyze.cv2.VideoCapture')
@patch('src.analyze.call_llm')
@patch('src.analyze.os.listdir')
@patch('src.analyze.open')
def test_analyze_video(mock_open, mock_listdir, mock_llm, mock_cap, mock_yolo):
    # Mock YOLO
    mock_model = mock_yolo.return_value
    mock_result = MagicMock()
    # Assume boxes.cls returns class indices, and names map them to strings
    # boxes.cls is a tensor usually, let's mock it as a list-like object
    mock_result.boxes.cls = [0.0, 1.0] 
    mock_result.names = {0: 'person', 1: 'bicycle'}
    # Model prediction call returns list of results
    mock_model.return_value = [mock_result] 
    # Also we might use track or predict
    mock_model.track.return_value = [mock_result]

    # Mock VideoCapture
    mock_cap_instance = mock_cap.return_value
    mock_cap_instance.isOpened.return_value = True
    # Simulate reading 5 frames then stopping (to test frame skipping)
    # We return dummy frames (numpy arrays usually, but string here for mock is okay if we don't process it with cv2 functions that expect array)
    # Actually YOLO expects array. Let's return a dummy object
    dummy_frame = MagicMock()
    mock_cap_instance.read.side_effect = [(True, dummy_frame)] * 5 + [(False, None)]
    mock_cap_instance.get.return_value = 30 # FPS
    
    # Mock Resources
    mock_listdir.return_value = ["char_desc.txt"]
    mock_file = MagicMock()
    mock_file.read.return_value = "Main character is a hero."
    mock_open.return_value.__enter__.return_value = mock_file
    
    # Mock LLM
    mock_llm.return_value = "Generated Prompt: A person riding a bicycle."
    
    video_path = "test.mp4"
    resource_dir = ".resources"
    
    result = analyze_video(video_path, resource_dir)
    
    assert "Generated Prompt" in result
    mock_yolo.assert_called()
    mock_llm.assert_called()
