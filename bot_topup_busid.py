import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# Isi ADMIN_ID di Railway Variables (angka ID Telegram kamu)
# Contoh: ADMIN_ID = 123456789
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

# Simpan order sementara di memori: {order_id: {"user_id": ..., "paket": ..., "status": ...}}
ORDERS = {}
ORDER_COUNTER = 1000

PAKET = {
    "kd_40k": ("Kodename / KD BUSSID", "Rp40.000"),
    "topup_25k": ("Paket TopUp Busid A", "Rp25.000"),
    "topup_50k": ("Paket TopUp Busid B", "Rp50.000"),
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    keyboard = [
        [InlineKeyboardButton("🛒 Order / TopUp", callback_data="menu_order")],
        [InlineKeyboardButton("📋 Bantuan (/help)", callback_data="menu_help")],
    ]
    await update.message.reply_text(
        "✅ Bot TopUp BUSID Online!\n\nPilih menu di bawah atau ketik /help.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    await update.message.reply_text(
        "📋 Menu TopUp BUSID\n"
        "• /start — Menu utama\n"
        "• /help — Daftar perintah\n"
        "• /topup — Pilih paket & bayar\n"
        "• /myid — Cek ID Telegram kamu"
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message and update.effective_user:
        await update.message.reply_text(f"ID Telegram kamu: `{update.effective_user.id}`", parse_mode="Markdown")


async def topup_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    keyboard = [
        [InlineKeyboardButton("KD BUSSID — Rp40.000", callback_data="buy_kd_40k")],
        [InlineKeyboardButton("TopUp A — Rp25.000", callback_data="buy_topup_25k")],
        [InlineKeyboardButton("TopUp B — Rp50.000", callback_data="buy_topup_50k")],
    ]
    await update.message.reply_text(
        "🚌 Pilih paket yang ingin diorder:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.from_user:
        return
    await query.answer()
    data = query.data or ""
    user_id = query.from_user.id

    if data == "menu_help":
        await query.message.reply_text("Ketik /topup untuk memilih paket atau /myid untuk cek ID.")
        return

    if data == "menu_order":
        keyboard = [
            [InlineKeyboardButton("KD BUSSID — Rp40.000", callback_data="buy_kd_40k")],
            [InlineKeyboardButton("TopUp A — Rp25.000", callback_data="buy_topup_25k")],
            [InlineKeyboardButton("TopUp B — Rp50.000", callback_data="buy_topup_50k")],
        ]
        await query.message.reply_text("🚌 Pilih paket:", reply_markup=InlineKeyboardMarkup(keyboard))
        return

    if data.startswith("buy_"):
        global ORDER_COUNTER
        kode = data.replace("buy_", "")
        if kode not in PAKET:
            return
        ORDER_COUNTER += 1
        order_id = f"ORD{ORDER_COUNTER}"
        nama_paket, harga = PAKET[kode]
        ORDERS[order_id] = {"user_id": user_id, "paket": nama_paket, "harga": harga, "status": "waiting_proof"}
        context.user_data["active_order"] = order_id

        await query.message.reply_text(
            f"🧾 Order dibuat: *{order_id}*\n"
            f"Paket: {nama_paket} ({harga})\n\n"
            "Silakan transfer sesuai nominal ke rekening/QRIS admin, lalu *kirim foto bukti transfer* ke chat ini.",
            parse_mode="Markdown",
        )
        return

    if data.startswith("acc_") or data.startswith("rej_"):
        if user_id != ADMIN_ID:
            await query.message.reply_text("⛔ Khusus admin.")
            return
        is_acc = data.startswith("acc_")
        order_id = data.replace("acc_", "").replace("rej_", "")
        order = ORDERS.get(order_id)
        if not order:
            await query.message.reply_text("Order tidak ditemukan.")
            return

        buyer_id = order["user_id"]
        if is_acc:
            order["status"] = "paid"
            await context.bot.send_message(
                chat_id=buyer_id,
                text=f"✅ Pembayaran *{order_id}* ({order['paket']}) DIKONFIRMASI!\nPesanan kamu sedang diproses admin.",
                parse_mode="Markdown",
            )
            await query.edit_message_caption(
                caption=(query.message.caption or "") + f"\n\n✅ ACC oleh admin ({order_id})"
            )
        else:
            order["status"] = "rejected"
            await context.bot.send_message(
                chat_id=buyer_id,
                text=f"❌ Bukti transfer *{order_id}* DITOLAK.\nSilakan kirim ulang bukti yang valid atau hubungi admin.",
                parse_mode="Markdown",
            )
            await query.edit_message_caption(
                caption=(query.message.caption or "") + f"\n\n❌ DITOLAK oleh admin ({order_id})"
            )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.photo or not update.effective_user:
        return
    user = update.effective_user
    order_id = context.user_data.get("active_order")
    if not order_id or order_id not in ORDERS:
        await update.message.reply_text("Pilih paket dulu lewat /topup sebelum kirim bukti transfer.")
        return

    if ADMIN_ID == 0:
        await update.message.reply_text("⚠️ ADMIN_ID belum diatur di Railway.")
        return

    order = ORDERS[order_id]
    photo_file_id = update.message.photo[-1].file_id
    keyboard = [
        [
            InlineKeyboardButton("✅ Terima", callback_data=f"acc_{order_id}"),
            InlineKeyboardButton("❌ Tolak", callback_data=f"rej_{order_id}"),
        ]
    ]
    caption = (
        f"📥 Bukti Transfer Baru\n"
        f"Order: {order_id}\n"
        f"User: @{user.username or '-'} ({user.id})\n"
        f"Paket: {order['paket']} — {order['harga']}"
    )
    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=photo_file_id,
        caption=caption,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    await update.message.reply_text(f"⏳ Bukti *{order_id}* sudah dikirim ke admin. Tunggu konfirmasi.", parse_mode="Markdown")


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        print("⚠️ BOT_TOKEN kosong!")
        return

    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("topup", topup_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    print("🤖 Bot is running...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
