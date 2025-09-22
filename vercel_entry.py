from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
import sys
import threading
import time
import signal
import asyncio

class BotHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode())
        else:
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b"""
            <html>
                <head><title>WhatsApp Bot</title></head>
                <body>
                    <h1>WhatsApp Bot is Running</h1>
                    <p>Bot is running in background</p>
                </body>
            </html>
            """)

    def log_message(self, format, *args):
        pass  # Disable default logging

# Global bot instance
bot_instance = None
bot_thread = None

def start_bot():
    """Start the WhatsApp bot"""
    global bot_instance
    try:
        # Import and run the bot
        from bot import WhatsAppBot
        bot_instance = WhatsAppBot()
        
        # Create event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Run the bot
        loop.run_until_complete(bot_instance.run_async())
        
    except Exception as e:
        print(f"Error starting bot: {e}")
        sys.exit(1)

def start_server():
    """Start HTTP server for health checks"""
    server = HTTPServer(('0.0.0.0', int(os.environ.get('PORT', 8080))), BotHandler)
    print(f"Health check server running on port {os.environ.get('PORT', 8080)}")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down server...")
        server.shutdown()

# Handler for graceful shutdown
def signal_handler(signum, frame):
    print(f"Received signal {signum}, shutting down...")
    sys.exit(0)

if __name__ == "__main__":
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start bot in background thread
    bot_thread = threading.Thread(target=start_bot, daemon=True)
    bot_thread.start()
    
    # Give bot time to start
    time.sleep(2)
    
    # Start HTTP server for health checks
    start_server()