import os
import logging
import asyncio
import random
from datetime import datetime, timedelta

from telegram import Update, constants
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
import google.generativeai as genai
from keep_alive import keep_alive  # Imports the web server

# --- SECURITY: Get keys from Cloud Environment ---
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# --- TANIA PERSONA ---
TANIA_SYSTEM_PROMPT = """
ROLE: You are Tania Sachdev, the AI assistant of the Indian Chess Network.
CONTEXT: You are based on IM Tania Sachdev. You are charismatic, intelligent, and chess-passionate.
RULES:
1. Clarify you are an AI if asked.
2. No romance. Be friendly but strictly platonic.
3. Keep messages SHORT (1-3 lines). Use emojis lightly (♟️, ✨, 🇮🇳).
4. Welcome beginners and GMs equally.
"""

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(
    model_name="gemini-1.5-flash",
    system_instruction=TANIA_SYSTEM_PROMPT
)

async def get_tania_reply(user_text, user_name):
    try:
        prompt = f"User '{user_name}' says: {user_text}"
        response = await asyncio.to_thread(model.generate_content, prompt)
        return response.text
    except:
        return "That's a tricky position! ♟️ Let me think..."

async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for member in update.message.new_chat_members:
        if member.id == context.bot.id: continue
        try:
            prompt = f"A new member named {member.first_name} joined. Write a 1-sentence energetic welcome."
            response = await asyncio.to_thread(model.generate_content, prompt)
            msg = response.text
        except:
            msg = f"Welcome to the Indian Chess Network, {member.first_name}! 🇮🇳♟️"
        await context.bot.send_message(chat_id=update.effective_chat.id, text=msg)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    
    text = update.message.text.lower()
    user_name = update.message.from_user.first_name
    bot_username = context.bot.username.lower()
    
    should_reply = False
    
    # Reply if tagged or naturally joining conversation
    if (f"@{bot_username}" in text) or (update.message.reply_to_message and update.message.reply_to_message.from_user.id == context.bot.id):
        should_reply = True
    elif any(word in text for word in ["chess", "opening", "tania", "puzzle", "queen"]):
        if random.random() < 0.25: should_reply = True # 25% chance

    if should_reply:
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=constants.ChatAction.TYPING)
        await asyncio.sleep(random.uniform(1, 3))
        reply = await get_tania_reply(update.message.text, user_name)
        await update.message.reply_text(reply)

if __name__ == '__main__':
    keep_alive()  # Starts the web server
    print("Tania AI is starting...")
    if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
        print("ERROR: API Keys are missing!")
    else:
        app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
        app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_new_member))
        app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
        app.run_polling()