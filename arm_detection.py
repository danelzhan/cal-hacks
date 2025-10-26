import cv2, numpy as np

# camera hints (driver-dependent; ignore errors if unsupported)
def lock_camera(cap):
    cap.set(cv2.CAP_PROP_AUTO_WB, 0)
    cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 4500)
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # 0.75 on some cams
    cap.set(cv2.CAP_PROP_EXPOSURE, -6)         # tune as needed

def filter_blue(frame, min_area=400):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # stabilize lighting: CLAHE on V
    h,s,v = cv2.split(hsv)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    v = clahe.apply(v)
    hsv = cv2.merge([h,s,v])

    # tighter "true blue" with some tolerance
    lower = np.array([108, 160, 90])   # H,S,V  (OpenCV H: 0–179)
    upper = np.array([124, 255, 255])

    mask = cv2.inRange(hsv, lower, upper)
    mask = cv2.medianBlur(mask, 5)
    k = np.ones((5,5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)

    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return frame, None

    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < min_area:
        return frame, None

    x,y,w,h = cv2.boundingRect(c)
    cx, cy = x + w//2, y + h//2

    # debug: report average hue inside the blob
    roi = hsv[y:y+h, x:x+w, 0]
    mean_h = int(cv2.mean(roi, mask[y:y+h, x:x+w])[0])

    cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)
    cv2.circle(frame, (cx,cy), 4, (0,0,255), -1)
    return frame, (cx, cy)

if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    lock_camera(cap)  # safe to keep even if it fails silently
    while True:
        ok, frame = cap.read()
        if not ok: break
        vis, loc = filter_blue(frame)
        cv2.imshow("blue detection", vis)
        if cv2.waitKey(1) == 27: break
    cap.release(); cv2.destroyAllWindows()
