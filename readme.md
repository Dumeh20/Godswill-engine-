# BC.Game Crash Prediction Bot

Telegram bot that predicts BC.Game crash outcomes using real-time data from WebSocket, Playwright, and Selenium.

## Features
- Real-time crash data collection
- Multiple data sources (WebSocket, Playwright, Selenium)
- Automatic signals every 3-5 minutes
- Target range: 1.6x - 3.5x
- West Africa Time (WAT)

## Deploy on Render

1. Fork this repository
2. Create a new Web Service on Render
3. Connect your GitHub repository
4. Add environment variable: `TELEGRAM_BOT_TOKEN`
5. Deploy!

## Local Development

```bash
pip install -r requirements.txt
playwright install chromium
python src/main.py