import numpy as np
from servo import set_pos_speed, read_pos

# ----- Kinematics -----
def A(a, alpha, d, theta):  # MDH: Rz(theta) Tz(d) Tx(a) Rx(alpha)
    ct, st = np.cos(theta), np.sin(theta)
    ca, sa = np.cos(alpha), np.sin(alpha)
    Rz = np.array([[ct,-st,0,0],[st,ct,0,0],[0,0,1,0],[0,0,0,1]])
    Tz = np.array([[1,0,0,0],[0,1,0,0],[0,0,1,d],[0,0,0,1]])
    Tx = np.array([[1,0,0,a],[0,1,0,0],[0,0,1,0],[0,0,0,1]])
    Rx = np.array([[1,0,0,0],[0,ca,-sa,0],[0,sa,ca,0],[0,0,0,1]])
    return Rz @ Tz @ Tx @ Rx

a  = np.array([0.055, 0.13 + 0.075, 0.15 + 0.040, 0.070, 0.040])   # meters
al =np.array([-np.pi/2, 0.0, 0.0, 0.0, np.pi/2])
d  = np.array([0.0, 0.0, 0.0, 0.0, 0.0])

def fk(q):  # q: 5x
    T = np.eye(4)
    for i in range(5):
        T = T @ A(a[i], al[i], d[i], q[i])
    return T[:3,3], T


# ----- Counts → Angles (centered) -----
def counts_to_angles_centered(m, counts_per_rev=4096):
    m = np.array(m, dtype=float)
    scale = 2 * np.pi / counts_per_rev
    return (m - counts_per_rev / 2.0) * scale

def angles_to_points(q, points_max=4096):
    q = np.array(q, dtype=float)
    # one full rotation = counts_per_rev counts = 2π radians
    scale = points_max / (2 * np.pi)
    # shift zero at 0 radians to midrange (points_max/2)
    return (q * scale) + (points_max / 2.0)



# ----- Jacobian (finite-diff, position only) -----
def jacobian(q, eps=1e-6):
    q = np.array(q, dtype=float); J = np.zeros((3,5))
    p0,_ = fk(q)
    for i in range(5):
        dq = q.copy(); dq[i]+=eps
        p1,_ = fk(dq)
        J[:,i] = (p1 - p0)/eps
    return J


# ----- IK with damped least squares -----
def ik_pos(ptarget, q0, iters=80, lam=1e-3, limits=None):
    q = q0.copy().astype(float)
    for _ in range(iters):
        p,_ = fk(q); e = ptarget - p
        if np.linalg.norm(e) < 1e-4: break
        J = jacobian(q)
        JT = J.T
        dq = JT @ np.linalg.inv(J@JT + (lam**2)*np.eye(3)) @ e
        q += dq
        if limits is not None:
            q = np.clip(q, limits[:,0], limits[:,1])
    return q

def wrap_pi(q):
    return (q + np.pi) % (2*np.pi) - np.pi


# ----- Example usage -----
m = [2242.23787689, 2150.6193904, 2553.29159259, 2302.08350891, 1190.23062811]   # live servo counts
q = counts_to_angles_centered(m, counts_per_rev=4000)

pos, T = fk(q)
print("Tip position (m):", pos)

limits = np.array([
    [0, 4096],   # joint1
    [0, 4096],   # joint2
    [0, 4096],   # joint3
    [0, 4096],   # joint4
    [0, 4096]    # joint5
])

target = np.array([0.15, -0.2, 0.1])  # meters
q_new = ik_pos(target, q, limits=limits)
q_new = angles_to_points(q_new)
print("Angles for target:", q_new)

def setServos():
    print(q_new[1])
    set_pos_speed(1, q_new[0], speed=700)
    set_pos_speed(2, q_new[1], speed=700)
    set_pos_speed(3, q_new[2], speed=700)
    set_pos_speed(4, q_new[3], speed=700)
    set_pos_speed(5, q_new[4], speed=700)


setServos()
print(fk(q))
