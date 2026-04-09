import json
import websocket
import threading
import time
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class BCGameWebSocket:
    def __init__(self, ws_url="wss://bc.game/socket.io/?EIO=4&transport=websocket"):
        self.ws_url = ws_url
        self.ws = None
        self.is_connected = False
        self.crash_history = []
        self.callbacks = []
        
    def connect(self):
        """Establish WebSocket connection"""
        try:
            self.ws = websocket.WebSocketApp(
                self.ws_url,
                on_open=self._on_open,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
                header={
                    'User-Agent': 'Mozilla/5.0',
                    'Origin': 'https://bc.game',
                    'Referer': 'https://bc.game/game/crash'
                }
            )
            
            wst = threading.Thread(target=self.ws.run_forever, daemon=True)
            wst.start()
            
            time.sleep(3)
            return self.is_connected
            
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            return False
    
    def _on_open(self, ws):
        self.is_connected = True
        logger.info("WebSocket connected")
        
        # Send handshake
        ws.send("40")
        time.sleep(0.5)
        
        # Subscribe to crash game
        subscribe = json.dumps({
            "type": "subscribe",
            "channel": "crash",
            "room": "crash_game"
        })
        ws.send(f'42["message",{json.dumps(subscribe)}]')
    
    def _on_message(self, ws, message):
        try:
            if message.startswith('42'):
                data = json.loads(message[2:])
                if isinstance(data, list) and len(data) >= 2:
                    event_data = data[1]
                    self._process_data(event_data)
        except Exception as e:
            pass
    
    def _process_data(self, data):
        try:
            if isinstance(data, str):
                data = json.loads(data)
            
            if data.get('type') == 'crash_result':
                crash_point = float(data.get('point', 0))
                crash_info = {
                    'value': crash_point,
                    'timestamp': datetime.now().isoformat(),
                    'source': 'websocket'
                }
                self.crash_history.append(crash_info)
                
                for callback in self.callbacks:
                    callback(crash_info)
                    
        except Exception as e:
            pass
    
    def _on_error(self, ws, error):
        logger.error(f"WebSocket error: {error}")
        self.is_connected = False
    
    def _on_close(self, ws, close_status_code, close_msg):
        logger.info("WebSocket disconnected")
        self.is_connected = False
    
    def add_callback(self, callback):
        self.callbacks.append(callback)
    
    def get_recent_crashes(self, limit=100):
        return self.crash_history[-limit:] if self.crash_history else []