import os
import time
import threading
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN = os.environ.get("HF_TOKEN")

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("Missing BOT_TOKEN or HF_TOKEN in environment variables!")

# 2. Initialize Telegram Bot & Flask App
bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# 3. Initialize OpenAI Client (Pointed to Hugging Face router)
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# 4. Telegram Bot Handlers
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Hello! I am your AI assistant. Send me a message and I'll reply!")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        # Show "typing..." status in Telegram while AI is thinking
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Call the Hugging Face API
        chat_completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-V4-Pro:novita",
            messages=[
                {
                    "role": "user",
                    "content": message.text,
                },
            ],
        )
        
        # Extract and send the AI's response
        reply = chat_completion.choices[0].message.content
        bot.reply_to(message, reply)
        
    except Exception as e:
        bot.reply_to(message, "Sorry, I encountered an error processing your request.")
        print(f"Error: {e}")

# 5. Flask Routes for Webhook & Health Check
@app.route(f'/{BOT_TOKEN}', methods=['POST'])
def webhook_endpoint():
    """Telegram will send incoming messages to this endpoint."""
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "OK", 200

@app.route('/')
def index():
    """Health check endpoint to keep Render happy."""
    return "Bot is running successfully!", 200

# 6. Startup Logic
if __name__ == "__main__":
    # Render assigns a port dynamically
    port = int(os.environ.get("PORT", 5000))
    
    # Render provides this environment variable for your app's public URL
    external_url = os.environ.get("RENDER_EXTERNAL_URL")
    
    if external_url:
        # If running on Render, set up Webhook
        bot.remove_webhook()
        time.sleep(1)
        bot.set_webhook(url=f"{external_url}/{BOT_TOKEN}")
        print(f"Webhook securely set to {external_url}/{BOT_TOKEN}")
    else:
        # Fallback to standard polling if you test this locally on your computer
        bot.remove_webhook()
        time.sleep(1)
        print("Running locally. Polling started...")
        threading.Thread(target=bot.infinity_polling, kwargs={"skip_pending": True}).start()

    # Start the Flask web server
    app.run(host="0.0.0.0", port=port)
