import requests
from datetime import datetime, timezone

# EirGrid public endpoint (Smart Grid Dashboard)
URL = "https://www.smartgriddashboard.com/DashboardService.svc/data"

# Aaj ki date UTC mein (simple test ke liye)
today = datetime.now(timezone.utc).strftime("%d-%b-%Y")

params = {
    "area": "demandactual",
    "region": "ALL",
    "datefrom": f"{today} 00:00",
    "dateto": f"{today} 23:59",
}

print(f"Fetching Irish grid demand for: {today} ...")
response = requests.get(URL, params=params, timeout=15)

print("Status Code:", response.status_code)

if response.status_code == 200:
    data = response.json()
    rows = data.get("Rows", [])
    print(f"Total rows received: {len(rows)}")
    if rows:
        print("First row sample:", rows[0])
        print("Latest row sample:", rows[-1])
else:
    print("Error:", response.text[:300])