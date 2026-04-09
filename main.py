import os
import asyncio
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import pytz

class TelegramBot:
    def __init__(self, token, predictor, web_collector, ws_listener):
        self.token = token
        self.predictor = predictor
        self.web_collector = web_collector
        self.ws_listener = ws_listener
        self.west_africa_tz = pytz.timezone('Africa/Lagos')
        self.auto_active = False
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command"""
        keyboard = [
            [InlineKeyboardButton("🎯 GET SIGNAL", callback_data='signal'),
             InlineKeyboardButton("🔄 AUTO ON", callback_data='auto_on')],
            [InlineKeyboardButton("📊 STATS", callback_data='stats'),
             InlineKeyboardButton("📜 HISTORY", callback_data='history')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "🚀 *BC.Game Crash Prediction Bot*\n\n"
            "• Real-time data from WebSocket + Playwright + Selenium\n"
            "• Target range: 1.6x - 3.5x\n"
            "• Automatic signals every 3-5 minutes\n\n"
            "Use /auto_on to start receiving signals!",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    
    async def get_signal(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Generate and send signal"""
        await update.message.reply_text("🔍 Analyzing crash patterns...", parse_mode='Markdown')
        
        # Collect latest data
        crashes = await self.web_collector.collect_all(200)
        self.predictor.update_history(crashes)
        
        signal = self.predictor.generate_signal()
        
        if signal and signal['confidence'] >= 70:
            message = self._format_signal(signal)
            await update.message.reply_text(message, parse_mode='Markdown')
        else:
            await update.message.reply_text(
                "⏳ No strong signal at this moment.\nAuto mode will notify you when ready.",
                parse_mode='Markdown'
            )
    
    async def auto_on(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start automatic signals"""
        self.auto_active = True
        await update.message.reply_text(
            "🔄 *Auto-signals activated!*\n\n"
            "You will receive signals every 3-5 minutes.\n"
            "Use /auto_off to stop.",
            parse_mode='Markdown'
        )
        
        # Start background task
        asyncio.create_task(self._auto_signal_loop(update.effective_chat.id, context))
    
    async def auto_off(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Stop automatic signals"""
        self.auto_active = False
        await update.message.reply_text("⏹️ *Auto-signals stopped*", parse_mode='Markdown')
    
    async def _auto_signal_loop(self, chat_id, context):
        """Background loop for automatic signals"""
        while self.auto_active:
            try:
                crashes = await self.web_collector.collect_all(200)
                self.predictor.update_history(crashes)
                
                signal = self.predictor.generate_signal()
                
                if signal and signal['confidence'] >= 75:
                    message = self._format_signal(signal)
                    await context.bot.send_message(chat_id=chat_id, text=message, parse_mode='Markdown')
                
                await asyncio.sleep(180)  # Wait 3 minutes
                
            except Exception as e:
                logger.error(f"Auto signal error: {e}")
                await asyncio.sleep(60)
    
    def _format_signal(self, signal):
        """Format signal message"""
        wat_time = datetime.now(self.west_africa_tz)
        stake_time = (wat_time + timedelta(seconds=signal['stake_seconds'])).strftime("%H:%M:%S")
        
        confidence_bar = "█" * (signal['confidence'] // 10) + "░" * (10 - signal['confidence'] // 10)
        
        return f"""
🔴 *BC.GAME CRASH SIGNAL* 🔴

📊 *Target:* `{signal['target_range'][0]}x - {signal['target_range'][1]}x`
🎯 *Confidence:* `{signal['confidence']}%`
`{confidence_bar}`

⏱️ *Stake at:* `{stake_time} WAT`
⚡ *Action:* `{signal['action']}`

📈 *Market:* Avg {signal['analysis']['avg_crash']}x | {signal['analysis']['trend']}

💡 Signal valid for 2 minutes
        """
    
    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show statistics"""
        crashes = self.predictor.crash_history
        stats = {
            'total': len(crashes),
            'avg': round(sum(c['value'] for c in crashes[-100:]) / 100, 2) if crashes else 0,
            'target_hits': len([c for c in crashes[-100:] if 1.6 <= c['value'] <= 3.5]) if crashes else 0
        }
        
        await update.message.reply_text(
            f"📊 *Statistics*\n\n"
            f"Total Crashes: `{stats['total']}`\n"
            f"Avg (100): `{stats['avg']}x`\n"
            f"Target Hits: `{stats['target_hits']}/100`\n"
            f"Hit Rate: `{stats['target_hits']}%`",
            parse_mode='Markdown'
        )
    
    async def show_history(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show recent history"""
        crashes = self.predictor.crash_history[-15:]
        
        if not crashes:
            await update.message.reply_text("No data yet")
            return
        
        text = "📜 *Recent Crashes*\n"
        for c in crashes:
            text += f"• `{c['value']}x`\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    
    async def run(self):
        """Run the bot"""
        app = Application.builder().token(self.token).build()
        
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(CommandHandler("signal", self.get_signal))
        app.add_handler(CommandHandler("auto_on", self.auto_on))
        app.add_handler(CommandHandler("auto_off", self.auto_off))
        app.add_handler(CommandHandler("stats", self.show_stats))
        app.add_handler(CommandHandler("history", self.show_history))
        
        app.add_handler(CallbackQueryHandler(self.get_signal, pattern='signal'))
        app.add_handler(CallbackQueryHandler(self.auto_on, pattern='auto_on'))
        app.add_handler(CallbackQueryHandler(self.show_stats, pattern='stats'))
        app.add_handler(CallbackQueryHandler(self.show_history, pattern='history'))
        
        await app.run_polling()