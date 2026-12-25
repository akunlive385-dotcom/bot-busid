import os
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler

# Token sudah diisi
TOKEN = "9140967974:AAFm62xPSdokrdiS582TPLJQa2-8Y5Ds0nM" 

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ Bot TopUp BUSID Online!\n\nKetik /help untuk menu.")

def main():
    # Prioritas token: Environment Variable > Hardcoded TOKEN
    token = os.environ.get('BOT_TOKEN', TOKEN)
    
    if not token:
        print("⚠️ Token kosong!")
        return

    app = ApplicationBuilder().token(token).build()
    
    start_handler = CommandHandler('start', start)
    app.add_handler(start_handler)
    
    print("🤖 Bot is running...")
    try:
        app.run_polling()
    except KeyboardInterrupt:
        print("Bot stopped.")

if __name__ == '__main__':
    main()
