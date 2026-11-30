# BolKhata

[![BolKhata](BolKhata.png)](https://youtu.be/UdJiOaO4w2Y)

A Hinglish voice-first shop assistant and counter ledger built for neighborhood kirana and retail storekeepers. BolKhata helps shop owners manage customer credit (*Udhaar*), payments (*Jama*), bill slips (*Parchi*), daily *Cashbook* entries, and inventory *Stock* and *Reorder* lists with low friction.

## Demo Video

Watch the walkthrough on YouTube: [BolKhata Demo on YouTube](https://youtu.be/UdJiOaO4w2Y)

## Key Features

- **Udhaar & Jama Ledger:** Track customer credit and repayments with live balance visibility.
- **Parchi Billing:** Create customer bill slips linked to store inventory.
- **Daily Cashbook:** Log cash sales, UPI collections, and shop expenses (*Kharcha*) in one place.
- **Stock & Reorder Tracking:** Monitor available and out-of-stock items alongside low-stock reorder lists.
- **Hinglish Voice & Local-First Workflow:** Designed for fast counter entry with local/browser fallbacks and SQLite storage without requiring secret API keys to start.

## Tech Stack & Repository Structure

- **Backend & Web App:** Python, FastAPI, HTML, CSS
- **Database:** SQLite (local persistence)
- **Containerization:** Docker & Docker Compose

```text
.
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   ├── controllers.py
│   ├── services.py
│   └── views/
│       ├── index.html
│       └── style.css
├── BolKhata.png
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Run with Docker Compose
```
docker compose up --build
```

## Run Locally with Python
```
pip install -r requirements.txt
```
```
uvicorn app.main:app --reload
```
