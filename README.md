# Retail Inventory Intelligence

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Claude API](https://img.shields.io/badge/Claude%20API-Anthropic-8A4FFF?style=for-the-badge)](https://anthropic.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=for-the-badge&logo=streamlit)](https://streamlit.io)

> An AI-powered retail inventory analytics app tracking stock levels, out-of-stock risk, and generating reorder recommendations — built for Canadian retail operations.

## Features

### Inventory Dashboard
Network snapshot with store scorecards, stock status by category, days-of-supply vs target, and monthly low-stock trend.

### Out-of-Stock Risk Analysis
Products ranked by urgency with AI root-cause explanation and recommended actions.

### AI Query — natural language to SQL
Ask any inventory question in plain English. Claude converts it to SQL and explains the result.

### Reorder Recommendation Assistant
Describe a stock situation — Claude writes a formatted reorder memo with quantities and timeline.

## Tech Stack
Python · Streamlit · Claude API · SQLite · Plotly · pandas

## Dataset
58 products across 6 categories, 8 Canadian store locations, 24,000+ weekly inventory snapshots (2024). Includes realistic anomalies — Halifax Dartmouth has chronic low stock on grocery items.

## Setup
```bash
git clone https://github.com/OmidAjami/retail-inventory-intelligence.git
cd retail-inventory-intelligence
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Built by
**Omid Ajami** — Data Analyst | Operations & AI
[LinkedIn](https://linkedin.com/in/omidajami) · [Portfolio](https://omidajami.github.io)
