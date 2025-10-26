import os, csv, cv2, numpy as np, time
from servo import read_pos
from lerobot.teleoperators.so101_leader import SO101LeaderConfig, SO101Leader
from lerobot.robots.so101_follower import SO101FollowerConfig, SO101Follower

width, height = 9, 7
csv_file = os.path.abspath("calibration_data.csv")  # absolute path
write_header = not os.path.exists(csv_file) or os.path.getsize(csv_file) == 0

robot = SO101Follower(SO101FollowerConfig(port="/dev/tty.usbmodem5A7A0187521", id="my_red_robot_arm"))
teleop = SO101Leader(SO101LeaderConfig(port="/dev/tty.usbmodem5A7A0185711", id="my_blue_leader_arm"))
robot.connect(); teleop.connect()

cv2.namedWindow("control", cv2.WINDOW_NORMAL)
cv2.imshow("control", 255 * np.ones((100, 100, 3), np.uint8))

with open(csv_file, "a", newline="") as f:
    w = csv.writer(f)
    if write_header:
        w.writerow(["col", "row", "j1", "j2", "j3", "j4", "j5"]); f.flush()

    for row in range(height):
        for col in range(width):
            while True:
                j1, j2, j3, j4, j5 = (read_pos(1), read_pos(2), read_pos(3), read_pos(4), read_pos(5))
                action = teleop.get_action()
                robot.send_action(action)

                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    cv2.destroyAllWindows()
                    exit(0)
                    
                if key == ord('r'):
                    # debounce so a long press writes only once
                    while (cv2.waitKey(1) & 0xFF) == ord('r'):
                        time.sleep(0.02)
                    break
                time.sleep(0.01)

            print(f"Recording pos {col},{row}: {j1}, {j2}, {j3}, {j4}, {j5}")
            w.writerow([col, row, j1, j2, j3, j4, j5]); f.flush()

cv2.destroyAllWindows()
