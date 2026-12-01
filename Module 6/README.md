# SmartFlow – Module 6: Admin Dashboard Backend (Melvin)

A beginner-friendly FastAPI backend for the four tasks assigned to Melvin:
1. Monitor multiple roads and parking facilities.
2. View vehicle counts and parking occupancy percentages.
3. Filter observations by location and time.
4. Generate daily, weekly, and monthly reports.

This is a backend API only. It does not include the React frontend or the database work assigned to other team members. For this runnable prototype, data is stored in a local SQLite database and initialized from the included CSV sample dataset.

## 1. Requirements
- Python 3.10 or newer
- Internet connection for installing packages

## 2. Install and run (Windows)
Open Command Prompt in this project folder:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open the interactive API documentation:
- http://127.0.0.1:8000/docs

Stop the server with `Ctrl + C`.

## 3. API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | API welcome message |
| `GET /api/health` | Check API/database status |
| `GET /api/dashboard/summary` | Total vehicle count and parking occupancy summary |
| `GET /api/roads` | Latest vehicle count for each road |
| `GET /api/parking` | Latest occupied, available, and total spaces plus occupancy percentage |
| `GET /api/observations` | Raw records with location/time filters |
| `GET /api/reports/daily` | Daily report |
| `GET /api/reports/weekly` | Weekly report (week starts Monday) |
| `GET /api/reports/monthly` | Monthly report |

## 4. Filter examples

Add query parameters after the endpoint:

```text
/api/roads?location=Central
/api/observations?location=Marathahalli&start_time=2026-10-20&end_time=2026-10-25
/api/dashboard/summary?start_time=2026-10-20&end_time=2026-10-31
/api/reports/daily?location=Central&start_date=2026-10-20&end_date=2026-10-31
/api/reports/weekly?start_date=2026-10-20&end_date=2026-10-31
/api/reports/monthly?start_date=2026-10-20&end_date=2026-10-31
```

`start_time` and `end_time` accept `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SS`.
Report `start_date` and `end_date` are inclusive.

## 5. How occupancy is calculated

```text
Available spaces = Total spaces - Occupied spaces
Occupancy percentage = (Occupied spaces / Total spaces) * 100
```

The summary endpoint totals the selected observation rows. The `/api/parking` endpoint reports the latest observation for each facility.

## 6. Dataset

`data/traffic_parking_sample.csv` contains sample records for four roads and four parking facilities across 12 days. It is synthetic demonstration data, not live CCTV or sensor data. On first startup, the API imports it into `smartflow.db`.

To reset the local database and reload the original CSV, stop the server and delete `smartflow.db`, then start the server again.

## 7. Project structure

```text
melvin_module6_admin_dashboard/
├── app/
│   ├── __init__.py
│   └── main.py
├── data/
│   └── traffic_parking_sample.csv
├── requirements.txt
└── README.md
```

## 8. Test the project

1. Start the server.
2. Open `/docs`.
3. Try `GET /api/roads` to see multiple roads.
4. Try `GET /api/parking` to see occupancy percentages.
5. Try `/api/observations?location=Central` to filter by location.
6. Try `/api/reports/daily`, `/api/reports/weekly`, and `/api/reports/monthly`.

## 9. Important project limitation

The included dataset is generated sample data. Real-time monitoring requires the traffic-detection and parking-detection modules to send their observations to this backend through an API or database integration. This project demonstrates Melvin's assigned backend features without claiming to connect to live cameras.
