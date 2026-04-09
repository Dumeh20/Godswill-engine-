import os
import asyncio
import logging
from dotenv import load_dotenv

from web_collector import WebCollector
from websocket_listener import BCGameWebSocket
from predictor import CrashPredictor
from telegram_bot import TelegramBot

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    # Get configuration
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    ws_url = os.environ.get('BC_GAME_WS_URL', 'wss://bc.game/socket.io/?EIO=4&transport=websocket')
    
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return
    
    # Initialize components
    web_collector = WebCollector()
    ws_listener = BCGameWebSocket(ws_url)
    predictor = CrashPredictor()
    
    # Start WebSocket in background
    ws_listener.connect()
    
    # Start Telegram bot
    bot = TelegramBot(token, predictor, web_collector, ws_listener)
    
    logger.info("Bot starting...")
    await bot.run()

if __name__ == "__main__":
    asyncio.run(main())