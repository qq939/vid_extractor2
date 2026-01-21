import cv2
import os
from ultralytics import YOLO
from typing import List, Set

def call_llm(prompt: str) -> str:
    """
    Mock LLM call. In production, this would call OpenAI or other API.
    """
    print(f"Calling LLM with prompt length: {len(prompt)}")
    # 这里应该调用实际的 LLM，比如 OpenAI
    # return client.chat.completions.create(...)
    return "Generated Prompt: A cinematic shot of a person riding a bicycle in a city street. High quality, 4k."

def analyze_video(video_path: str, resource_dir: str) -> str:
    """
    分析视频并生成提示词
    """
    if not video_path:
        return "Error: No video path provided"
        
    # 1. Load YOLO model
    # 使用 yolov8n.pt (nano) 速度最快
    try:
        model = YOLO('yolov8n.pt')
    except Exception as e:
        print(f"Error loading YOLO: {e}")
        return "Error loading model"

    # 2. Open Video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return "Error: Could not open video"
        
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0:
        fps = 30 # Default
        
    # 每秒采样一帧，避免处理所有帧
    frame_interval = int(fps) 
    frame_count = 0
    
    detected_objects: Set[str] = set()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        if frame_count % frame_interval == 0:
            # Analyze frame
            # results = model(frame) # predict
            # 使用 track 可以保持 ID，但这里我们只需要识别出现的元素
            try:
                results = model(frame, verbose=False)
                for result in results:
                    names = result.names
                    for cls_idx in result.boxes.cls:
                        class_name = names[int(cls_idx)]
                        detected_objects.add(class_name)
            except Exception as e:
                print(f"YOLO inference error: {e}")
                
        frame_count += 1
        
    cap.release()
    
    # 3. Read Resources
    context = ""
    if os.path.exists(resource_dir):
        try:
            for filename in os.listdir(resource_dir):
                if filename.endswith(".txt"):
                    file_path = os.path.join(resource_dir, filename)
                    with open(file_path, 'r', encoding='utf-8') as f:
                        context += f"\n[{filename}]: {f.read()}"
        except Exception as e:
            print(f"Error reading resources: {e}")
            
    # 4. Construct Prompt
    detected_str = ", ".join(detected_objects)
    prompt = f"""
    Analyze the following video content and generate a video generation prompt (e.g. for Sora/Runway).
    
    Detected Objects/Actions in video: {detected_str}
    
    Additional Context (Characters/Background):
    {context}
    
    Output a detailed visual description prompt.
    """
    
    # 5. Call LLM
    return call_llm(prompt)
