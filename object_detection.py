import cv2
import time
import math
from ultralytics import YOLO

def pixels_to_cm(x, y, frame_width, frame_height, camera_height_cm, camera_angle):
    """
    Convert pixel coordinates to real-world cm from top left
    (kept for future use if detections provide pixel centers)
    """
    angle_rad = math.radians(camera_angle)
    horizontal_fov = math.radians(60)
    vertical_fov = horizontal_fov * (frame_height / frame_width)

    pixel_y_ratio = y / frame_height
    # avoid division by zero if angle is zero
    if abs(math.tan(angle_rad)) < 1e-6:
        ground_distance = float("inf")
    else:
        ground_distance = camera_height_cm / math.tan(angle_rad)
    y_cm = ground_distance * (1 - pixel_y_ratio)

    pixel_x_ratio = (x - frame_width / 2) / frame_width
    x_cm = ground_distance * math.tan(horizontal_fov / 2) * 2 * pixel_x_ratio if ground_distance != float("inf") else float("inf")

    return x_cm, y_cm

def capture_and_detect(camera_height_cm=100, camera_angle=45):
    """
    Capture a frame and run YOLO detection to get object labels and positions.
    Returns:
        detections: list of tuples (label, confidence, (x_cm, y_cm))
    """
    # Initialize YOLO model
    model = YOLO("yolo11n.pt")
    
    # Capture frame
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)
        if not cap.isOpened():
            raise RuntimeError("Could not open any camera")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    time.sleep(0.1)

    ret, frame = cap.read()
    cap.release()
    if not ret or frame is None:
        raise RuntimeError("Failed to grab frame from camera")

    # Run YOLO detection
    results = model(frame)[0]
    detections = []

    # Process each detection
    for box in results.boxes:
        # Get box coordinates
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        
        # Calculate center point
        center_x = (x1 + x2) / 2
        center_y = (y1 + y2) / 2
        
        # Convert pixel coordinates to cm
        x_cm, y_cm = pixels_to_cm(
            center_x, center_y,
            frame.shape[1], frame.shape[0],
            camera_height_cm, camera_angle
        )
        
        # Get label and confidence
        class_id = int(box.cls[0])
        label = model.names[class_id]
        confidence = float(box.conf[0])
        
        detections.append((label, confidence, (x_cm, y_cm)))

    return detections
