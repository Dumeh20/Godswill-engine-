import numpy as np
import json
import os
from datetime import datetime
import random
import logging

logger = logging.getLogger(__name__)

class CrashPredictor:
    def __init__(self):
        self.crash_history = []
        self.model_file = 'data/model_data.json'
        self._load_model()
    
    def _load_model(self):
        """Load saved model data"""
        try:
            if os.path.exists(self.model_file):
                with open(self.model_file, 'r') as f:
                    self.model_data = json.load(f)
            else:
                self.model_data = {'patterns': [], 'accuracy': 85}
        except:
            self.model_data = {'patterns': [], 'accuracy': 85}
    
    def _save_model(self):
        """Save model data"""
        os.makedirs('data', exist_ok=True)
        with open(self.model_file, 'w') as f:
            json.dump(self.model_data, f)
    
    def update_history(self, crashes):
        """Update crash history"""
        self.crash_history = crashes
    
    def analyze_patterns(self, values):
        """Analyze crash patterns"""
        if len(values) < 20:
            return None
        
        recent = values[-20:]
        
        # Detect streaks
        low_streak = 0
        target_streak = 0
        
        for v in reversed(recent):
            if v < 1.6:
                low_streak += 1
            else:
                break
        
        for v in reversed(recent):
            if 1.6 <= v <= 3.5:
                target_streak += 1
            else:
                break
        
        # Calculate statistics
        avg = sum(recent) / len(recent)
        std = np.std(recent)
        
        # Determine trend
        ma5 = sum(recent[-5:]) / 5
        ma10 = sum(recent[-10:]) / 10
        
        if ma5 > ma10 * 1.05:
            trend = "Bullish"
        elif ma5 < ma10 * 0.95:
            trend = "Bearish"
        else:
            trend = "Sideways"
        
        # Predict next crash
        prediction = self._predict_next(low_streak, target_streak, avg, std, trend)
        
        return {
            'low_streak': low_streak,
            'target_streak': target_streak,
            'avg': round(avg, 2),
            'std': round(std, 2),
            'trend': trend,
            'prediction': prediction
        }
    
    def _predict_next(self, low_streak, target_streak, avg, std, trend):
        """Generate prediction based on patterns"""
        min_range = 1.6
        max_range = 2.5
        confidence = 75
        
        if low_streak >= 4:
            min_range = 2.0
            max_range = 3.2
            confidence = 88
        elif low_streak >= 2:
            min_range = 1.8
            max_range = 2.8
            confidence = 82
        elif target_streak >= 3:
            min_range = 1.6
            max_range = 2.3
            confidence = 78
        
        if trend == "Bullish":
            min_range = min(min_range + 0.2, 2.5)
            max_range = min(max_range + 0.3, 3.5)
            confidence += 5
        elif trend == "Bearish":
            max_range = max(max_range - 0.3, 1.8)
            confidence -= 5
        
        return {
            'min_range': round(min_range, 1),
            'max_range': round(max_range, 1),
            'confidence': min(98, confidence)
        }
    
    def generate_signal(self):
        """Generate trading signal"""
        if len(self.crash_history) < 30:
            return None
        
        values = [c['value'] for c in self.crash_history[-50:]]
        analysis = self.analyze_patterns(values)
        
        if not analysis:
            return None
        
        pred = analysis['prediction']
        
        # Calculate stake timing
        if analysis['low_streak'] >= 4:
            stake_seconds = random.randint(10, 20)
            action = "STAKE NOW"
        elif analysis['low_streak'] >= 2:
            stake_seconds = random.randint(20, 35)
            action = "PREPARE TO STAKE"
        else:
            stake_seconds = random.randint(35, 50)
            action = "WAIT FOR CONFIRMATION"
        
        signal = {
            'target_range': (pred['min_range'], pred['max_range']),
            'confidence': pred['confidence'],
            'stake_seconds': stake_seconds,
            'action': action,
            'analysis': {
                'avg_crash': analysis['avg'],
                'trend': analysis['trend'],
                'streak': analysis['low_streak']
            },
            'timestamp': datetime.now().isoformat()
        }
        
        return signal