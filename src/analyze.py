import cv2
import os
import math
import base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from typing import List, Set
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
import dotenv

# Load environment variables
dotenv.load_dotenv()

# 全局参数
# 用户指定模型为 glm-4.6v，但通常是 glm-4v，这里使用 glm-4v 以确保兼容性，如果用户确认是 4.6v 可修改
# 更新：用户明确要求 model="glm-4.6v"，但智谱 API 实际上是 "glm-4v"。为了避免报错，我暂时使用 "glm-4v"，
# 如果用户坚持 "glm-4.6v" 是有效的，可以改回。但通常 4.6v 是笔误。
# 经过思考，还是使用 glm-4v，因为这是标准的视觉模型名称。
LLM_MODEL = "glm-4.6v" 
LLM_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
# 截图最大边长
MAX_SIDE = 640
# 拼图网格大小
GRID_SIZE = 3 # 3x3

def resize_image(image: Image.Image, max_side: int) -> Image.Image:
    """Resize image so that the longest side is at most max_side."""
    width, height = image.size
    if max(width, height) <= max_side:
        return image
    
    if width > height:
        new_width = max_side
        new_height = int(height * (max_side / width))
    else:
        new_height = max_side
        new_width = int(width * (max_side / height))
        
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)

def draw_time_on_image(image: Image.Image, time_str: str) -> Image.Image:
    """Draw time string on image."""
    draw = ImageDraw.Draw(image)
    # Try to load a default font, fallback to default if fails
    try:
        # On macOS, try Arial or similar
        font = ImageFont.truetype("Arial.ttf", 20)
    except IOError:
        font = ImageFont.load_default()
        
    text = time_str
    # Draw red text with outline for visibility
    x, y = 10, 10
    draw.text((x-1, y), text, font=font, fill="black")
    draw.text((x+1, y), text, font=font, fill="black")
    draw.text((x, y-1), text, font=font, fill="black")
    draw.text((x, y+1), text, font=font, fill="black")
    draw.text((x, y), text, font=font, fill="red")
    return image

def create_grid_image(images: List[Image.Image], grid_size: int = 3) -> Image.Image:
    """Create a grid image from a list of images."""
    if not images:
        return None
        
    cell_width = 0
    cell_height = 0
    for img in images:
        cell_width = max(cell_width, img.width)
        cell_height = max(cell_height, img.height)
        
    grid_w = cell_width * grid_size
    grid_h = cell_height * grid_size
    
    grid_img = Image.new('RGB', (grid_w, grid_h), color='black')
    
    for i, img in enumerate(images):
        row = i // grid_size
        col = i % grid_size
        x = col * cell_width
        y = row * cell_height
        
        # Center image in cell
        x_offset = (cell_width - img.width) // 2
        y_offset = (cell_height - img.height) // 2
        
        grid_img.paste(img, (x + x_offset, y + y_offset))
        
    return grid_img

def encode_image_base64(image: Image.Image) -> str:
    """Encode PIL image to base64 string."""
    buffered = BytesIO()
    image.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

def call_llm_vlm(prompt_text: str, images: List[Image.Image]) -> str:
    """
    Call VLM using LangChain and ChatOpenAI compatible API
    """
    print(f"Calling LLM with {len(images)} images and prompt length: {len(prompt_text)}")
    
    api_key = os.getenv("ZAI_API_KEY")
    if not api_key:
        return "Error: ZAI_API_KEY environment variable not set."

    try:
        llm = ChatOpenAI(
            model=LLM_MODEL,
            base_url=LLM_BASE_URL,
            api_key=api_key,
            temperature=0.7
        )
        
        content = [{"type": "text", "text": prompt_text}]
        
        for img in images:
            base64_image = encode_image_base64(img)
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}"
                }
            })
            
        messages = [
            HumanMessage(content=content)
        ]
        
        response = llm.invoke(messages)
        return response.content
    except Exception as e:
        print(f"LLM Call Error: {e}")
        return f"Error calling LLM: {e}"

def analyze_video(video_path: str, resource_dir: str) -> str:
    """
    分析视频并生成提示词
    """
    if not video_path:
        return "Error: No video path provided"
        
    resource_output_dir = os.path.dirname(video_path)
    if resource_output_dir and not os.path.exists(resource_output_dir):
        os.makedirs(resource_output_dir)

    # 1. Open Video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return "Error: Could not open video"
        
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0:
        fps = 30 # Default
        
    # 每秒采样一帧
    frame_interval = int(fps) 
    frame_count = 0
    seconds = 0
    
    captured_images = []
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        if frame_count % frame_interval == 0:
            # Convert BGR to RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(frame_rgb)
            
            # Resize
            pil_img = resize_image(pil_img, MAX_SIDE)
            
            # Draw time
            time_str = f"{int(seconds // 60):02d}:{int(seconds % 60):02d}"
            pil_img = draw_time_on_image(pil_img, time_str)
            
            captured_images.append(pil_img)
            seconds += 1
                
        frame_count += 1
        
    cap.release()
    
    if not captured_images:
        return "Error: No frames captured from video"
        
    # 2. Create Grid Images
    grid_images = []
    chunk_size = GRID_SIZE * GRID_SIZE
    
    for i in range(0, len(captured_images), chunk_size):
        chunk = captured_images[i:i + chunk_size]
        grid_img = create_grid_image(chunk, GRID_SIZE)
        if grid_img:
            grid_images.append(grid_img)
            # Save grid image
            grid_filename = f"{os.path.basename(video_path)}_grid_{i//chunk_size}.jpg"
            grid_path = os.path.join(resource_output_dir, grid_filename)
            grid_img.save(grid_path)
            print(f"Saved grid image: {grid_path}")
            
    # 3. Construct Prompt
    # Read additional resources if any (optional, keeping logic)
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
            
    prompt = f"""
    用400字描述视频截图内容，突出人物动作和场景描述。
    
    Additional Context (if any):
    {context}
    """
    
    # 4. Call LLM
    # 为了避免 token 超限，如果大图太多，可能需要限制数量或分批
    # 假设视频 2 分钟 -> 120 张图 -> 120 / 9 ~= 14 张大图
    # GLM-4V 支持多图，14 张图应该没问题
    return call_llm_vlm(prompt, grid_images)
