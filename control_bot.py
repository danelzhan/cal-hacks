import requests

API = "http://10.0.17.81/"

# init
requests.post(f"{API}/move/init")

# move to absolute position/orientation
payload = {"x": 0, "y": 10, "z": 15, "rx": 0, "ry": 0, "rz": 0, "open": 0}
r = requests.post(f"{API}/move/absolute", json=payload)
print(r.json())
