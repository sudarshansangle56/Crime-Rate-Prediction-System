# CrimeSight – Crime Rate Prediction System

A Flask-based crime analytics and prediction web app built for college BE projects.

## Project Structure

```
crime_predictor/
├── app.py                  # Flask backend (all routes + ML)
├── requirements.txt
├── uploads/
│   └── crime_dataset_india.csv   # Pre-loaded dataset
├── reports/                # Generated PDF reports saved here
├── templates/
│   └── index.html          # Single-page frontend
└── static/
    ├── css/style.css       # Dark cinematic theme
    └── js/main.js          # Frontend logic
```

## Setup & Run

```bash
# 1. Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py

# 4. Open browser
http://localhost:5000
```

## Features

| Feature | Description |
|---|---|
| **Upload Dataset** | Upload any Kaggle crime CSV — auto-detects columns |
| **Dashboard** | Total records, cities, top crime city, risk level |
| **Crime Insights** | AI-style text insights generated from data patterns |
| **Visual Analytics** | Bar, Pie & Line charts (Matplotlib, dark theme) |
| **City Analysis** | Per-city breakdown with crime distribution & year trend |
| **Weapon Breakdown** | Top weapons used per city (bonus visual) |
| **Risk Level** | 🟢 Low / 🟡 Medium / 🔴 High based on percentile ranking |
| **Crime Prediction** | Linear Regression — predicts next year's crime count |
| **PDF Report** | Downloadable report with stats, tables & prediction |

## Dataset

The included `crime_dataset_india.csv` covers 29 cities across India (2020–2024)  
with 40,160 records and 14 columns including city, crime domain, weapon, victim info.

Source: Kaggle – India Crime Dataset

## Tech Stack

- **Backend**: Python 3.10+, Flask 3.0
- **ML**: Scikit-learn (LinearRegression), Pandas, NumPy
- **Visualization**: Matplotlib (server-side PNG generation)
- **PDF**: ReportLab
- **Frontend**: HTML5, CSS3 (custom), Vanilla JavaScript, Bootstrap 5
