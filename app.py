from lerobot.robots.so101_follower import SO101FollowerConfig, SO101Follower
from lerobot.teleoperators.so101_leader import SO101LeaderConfig, SO101Leader



def follow_callibrate():
    config = SO101FollowerConfig(
        port="/dev/tty.usbmodem5A7A0186611",
        id="my_awesome_follower_arm",
    )   

    follower = SO101Follower(config)
    follower.connect(calibrate=False)
    follower.calibrate()
    follower.disconnect()

def lead_callibrate():
    config = SO101LeaderConfig(
        port="/dev/tty.usbmodem5A7A0185711",
        id="my_awesome_leader_arm",
    )

    leader = SO101Leader(config)
    leader.connect(calibrate=False)
    leader.calibrate()
    leader.disconnect()

lead_callibrate()