import telebot
from telebot import types
import config
import database
import ai_analyzer
from datetime import date, datetime
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

bot = telebot.TeleBot(config.BOT_TOKEN)

# User states dictionary to track interactive sessions
# E.g., user_states[chat_id] = "waiting_for_photo"
user_states = {}
current_quiz = {} # current_quiz[chat_id] = {question_index: X, correct_count: Y}

def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_scan = types.KeyboardButton("📸 Axlatni Rasmga Olish")
    btn_profile = types.KeyboardButton("👤 Mening Profilim")
    btn_shop = types.KeyboardButton("🎁 Sovg'alar Do'koni")
    btn_ranking = types.KeyboardButton("🏆 Top Reyting")
    btn_quiz = types.KeyboardButton("❓ Eco-Viktorina")
    btn_referral = types.KeyboardButton("👥 Taklif Qilish")
    
    markup.add(btn_scan)
    markup.add(btn_profile, btn_shop)
    markup.add(btn_ranking, btn_quiz)
    markup.add(btn_referral)
    return markup

@bot.message_handler(commands=['start'])
def handle_start(message):
    chat_id = message.chat.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Check for referral payload
    referred_by = None
    args = message.text.split()
    if len(args) > 1:
        try:
            referred_by = int(args[1])
        except ValueError:
            pass
            
    database.register_user(chat_id, username, first_name, referred_by)
    
    welcome_text = (
        f"👋 **Salom, {first_name}! Eco Sirdaryo botiga xush kelibsiz!**\n\n"
        "🌱 Bu bot orqali siz Sirdaryo viloyatidagi ekologik holatni yaxshilashga o'z hissangizni qo'shishingiz va "
        "har bir topshirgan chiqindingiz uchun **koin (tanga)** yig'ishingiz mumkin!\n\n"
        "🔥 **Tizim qoidalari:**\n"
        f"🍾 Shisha axlatlar — {config.COINS_SHISHA} coin\n"
        f"📦 Qog'oz / Karton — {config.COINS_QOGOZ} coin\n"
        f"🥤 Plastik idishlar — {config.COINS_PLASTIK} coin\n"
        f"🥫 Konserva / Metall — {config.COINS_KONSERVA} coin\n\n"
        "🎁 Yig'ilgan tangalarni **kepka, fudbolka yoki noutbuk** kabi ajoyib sovg'alarga almashtiring!\n\n"
        "Boshlash uchun pastdagi menyudan foydalaning. 👇"
    )
    bot.send_message(chat_id, welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "👤 Mening Profilim")
def handle_profile(message):
    chat_id = message.chat.id
    user = database.get_user(chat_id)
    if not user:
        return
        
    stats = database.get_user_stats(chat_id)
    rank = database.get_user_rank(chat_id)
    
    # Calculate achievement rank/title
    total_scans = stats["total_scans"]
    if total_scans >= 50:
        title = "🏅 Eco-Superqahramon"
    elif total_scans >= 20:
        title = "🥈 Eco-Faol"
    elif total_scans >= 5:
        title = "🥉 Eco-Haskor"
    else:
        title = "🌱 Eco-Boshlovchi"
        
    profile_text = (
        "✨ **Eco-Profiliz** ✨\n\n"
        f"👤 **Ism:** {user['first_name']}\n"
        f"🏷 **Foydalanuvchi nomi:** @{user['username'] if user['username'] else 'yo`q'}\n"
        f"👑 **Unvon:** {title}\n"
        f"🏆 **Reytingdagi o'rningiz:** {rank}-chi o'rin\n\n"
        f"💰 **Sizdagi Coinlar:** {user['coins']} 🪙\n"
        f"📸 **Jami tasdiqlangan rasmlar:** {stats['total_scans']} ta\n\n"
        "📊 **Chiqindi turlari bo'yicha ulushingiz:**\n"
        f"🥤 Plastik: {stats['categories'].get('plastik', 0)} ta\n"
        f"🍾 Shisha: {stats['categories'].get('shisha', 0)} ta\n"
        f"📦 Qog'oz: {stats['categories'].get('qogoz', 0)} ta\n"
        f"🥫 Konserva: {stats['categories'].get('konserva', 0)} ta\n\n"
        "Doimiy faol bo'ling va eng yuqori sovg'alarga ega bo'ling! 🚀"
    )
    bot.send_message(chat_id, profile_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "📸 Axlatni Rasmga Olish")
def handle_scan_request(message):
    chat_id = message.chat.id
    user_states[chat_id] = "waiting_for_photo"
    
    instruction = (
        "📸 **Axlat rasmini yuboring!**\n\n"
        "Rasmda chiqindilar aniq ko'rinishi lozim. Rasm yuklangandan so'ng smart AI tizimimiz uni "
        "tahlil qiladi va tegishli ballarni avtomatik tarzda hisobingizga qo'shadi.\n\n"
        "⚠️ _Iltimos, faqat haqiqiy chiqindi rasmini yuboring. Tizimni aldashga urinishlar bloklanishga olib kelishi mumkin!_"
    )
    # Cancel button
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(types.KeyboardButton("❌ Bekor qilish"))
    bot.send_message(chat_id, instruction, reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "❌ Bekor qilish")
def handle_cancel(message):
    chat_id = message.chat.id
    user_states.pop(chat_id, None)
    bot.send_message(chat_id, "Bosh menyuga qaytildi.", reply_markup=get_main_keyboard())

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    chat_id = message.chat.id
    if user_states.get(chat_id) != "waiting_for_photo":
        bot.send_message(chat_id, "Iltimos, avval menyudan **📸 Axlatni Rasmga Olish** bo'limini tanlang.", parse_mode="Markdown")
        return
        
    # Reset state
    user_states.pop(chat_id, None)
    
    # Send processing message
    processing_msg = bot.send_message(chat_id, "⏳ Rasm yuklanmoqda va AI tomonidan tahlil qilinmoqda...")
    
    try:
        # Get largest photo size
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        # Analyze
        res = ai_analyzer.classify_trash_image(downloaded_file)
        
        bot.delete_message(chat_id, processing_msg.message_id)
        
        if res["success"]:
            trash_type = res["type"]
            explanation = res["explanation"]
            
            if trash_type == "other":
                bot.send_message(
                    chat_id, 
                    f"❌ **Tahlil natijasi:** Bu rasmda tizimimiz tomonidan taqdirlanadigan chiqindi topilmadi.\n\nℹ️ {explanation}\n\nQayta urinib ko'ring.",
                    reply_markup=get_main_keyboard(),
                    parse_mode="Markdown"
                )
            else:
                # Add coins
                coin_map = {
                    "shisha": config.COINS_SHISHA,
                    "qogoz": config.COINS_QOGOZ,
                    "plastik": config.COINS_PLASTIK,
                    "konserva": config.COINS_KONSERVA
                }
                earned = coin_map[trash_type]
                database.add_coins(chat_id, earned)
                database.log_upload(chat_id, trash_type, earned, message.photo[-1].file_id, "approved")
                
                type_labels = {
                    "shisha": "🍾 Shisha",
                    "qogoz": "📦 Qog'oz",
                    "plastik": "🥤 Plastik",
                    "konserva": "🥫 Konserva"
                }
                
                success_text = (
                    f"🎉 **Tabriklaymiz! Chiqindi muvaffaqiyatli aniqlandi!**\n\n"
                    f"📂 **Turi:** {type_labels[trash_type]}\n"
                    f"💰 **Yutuq:** +{earned} coin 🪙\n"
                    f"ℹ️ **Tavsif:** {explanation}\n\n"
                    "Atrof-muhitni toza saqlashda davom eting! 🌟"
                )
                bot.send_message(chat_id, success_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")
        else:
            # Fallback when Gemini key is not set or API fails
            if res.get("error_type") == "no_api_key":
                # Let user manually choose the type
                markup = types.InlineKeyboardMarkup(row_width=2)
                markup.add(
                    types.InlineKeyboardButton("🥤 Plastik (+15)", callback_data=f"manual_plastik_{message.photo[-1].file_id}"),
                    types.InlineKeyboardButton("🍾 Shisha (+5)", callback_data=f"manual_shisha_{message.photo[-1].file_id}"),
                    types.InlineKeyboardButton("📦 Qog'oz (+7)", callback_data=f"manual_qogoz_{message.photo[-1].file_id}"),
                    types.InlineKeyboardButton("🥫 Konserva (+10)", callback_data=f"manual_konserva_{message.photo[-1].file_id}"),
                    types.InlineKeyboardButton("❌ Chiqindi emas", callback_data="manual_other")
                )
                bot.send_message(
                    chat_id,
                    "👋 Tizim hozirda tekshirmoqda. Iltimos, chiqindi turini qo'lda tanlang. Rasm adminlar tomonidan tekshirilishi mumkin:",
                    reply_markup=markup
                )
            else:
                bot.send_message(
                    chat_id,
                    f"❌ Tahlil paytida xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring.\n{res.get('explanation', '')}",
                    reply_markup=get_main_keyboard()
                )
    except Exception as e:
        logger.error(f"Error handling photo: {e}")
        bot.send_message(chat_id, "⚠️ Rasm qayta ishlashda kutilmagan xatolik. Qayta urinib ko'ring.", reply_markup=get_main_keyboard())

@bot.callback_query_handler(func=lambda call: call.data.startswith("manual_"))
def handle_manual_selection(call):
    chat_id = call.message.chat.id
    data_parts = call.data.split("_")
    
    # format: manual_[type]_[file_id]
    trash_type = data_parts[1]
    
    # Remove the inline keyboard to prevent double clicks
    bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=None)
    
    if trash_type == "other":
        bot.send_message(chat_id, "Tushunarli. Chiqindi yuborish bekor qilindi.", reply_markup=get_main_keyboard())
        return
        
    file_id = data_parts[2] if len(data_parts) > 2 else "manual"
    
    coin_map = {
        "shisha": config.COINS_SHISHA,
        "qogoz": config.COINS_QOGOZ,
        "plastik": config.COINS_PLASTIK,
        "konserva": config.COINS_KONSERVA
    }
    earned = coin_map[trash_type]
    
    database.add_coins(chat_id, earned)
    database.log_upload(chat_id, trash_type, earned, file_id, "approved")
    
    type_labels = {
        "shisha": "🍾 Shisha",
        "qogoz": "📦 Qog'oz",
        "plastik": "🥤 Plastik",
        "konserva": "🥫 Konserva"
    }
    
    success_text = (
        f"🎉 **Rahmat! Chiqindi turi qo'lda kiritildi!**\n\n"
        f"📂 **Turi:** {type_labels[trash_type]}\n"
        f"💰 **Yutuq:** +{earned} coin 🪙\n\n"
        "Hisobingiz to'ldirildi. Eko-qahramonlik uchun rahmat! 🌟"
    )
    bot.send_message(chat_id, success_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "🏆 Top Reyting")
def handle_ranking(message):
    chat_id = message.chat.id
    top_users = database.get_top_users(10)
    
    leaderboard_text = "🏆 **Eco Sirdaryo Top-10 Reytingi** 🏆\n\n"
    
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    
    for idx, user in enumerate(top_users):
        medal = medals[idx] if idx < len(medals) else "👤"
        name = user["first_name"]
        username = f"(@{user['username']})" if user["username"] else ""
        coins = user["coins"]
        leaderboard_text += f"{medal} {name} {username} — **{coins} coin**\n"
        
    if not top_users:
        leaderboard_text += "Hozircha faol foydalanuvchilar mavjud emas."
        
    leaderboard_text += "\n🚀 Ro'yxatning tepasiga chiqish uchun ko'proq axlat rasmga oling va do'stlaringizni taklif qiling!"
    bot.send_message(chat_id, leaderboard_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "🎁 Sovg'alar Do'koni")
def handle_shop(message):
    chat_id = message.chat.id
    user = database.get_user(chat_id)
    if not user:
        return
        
    shop_text = (
        "🎁 **Eco Sirdaryo Sovg'alar Do'koni** 🎁\n\n"
        f"Sizning hisobingiz: **{user['coins']} coin** 🪙\n\n"
        "Kerakli sovg'ani tanlang va buyurtma bering:"
    )
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, item in config.REWARDS_SHOP.items():
        markup.add(
            types.InlineKeyboardButton(
                f"{item['name']} — {item['price']} coin",
                callback_data=f"buy_{key}"
            )
        )
        
    bot.send_message(chat_id, shop_text, reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def handle_purchase(call):
    chat_id = call.message.chat.id
    reward_key = call.data.split("_")[1]
    
    if reward_key not in config.REWARDS_SHOP:
        bot.answer_callback_query(call.id, "Mahsulot topilmadi.")
        return
        
    item = config.REWARDS_SHOP[reward_key]
    user = database.get_user(chat_id)
    
    if user["coins"] < item["price"]:
        bot.answer_callback_query(call.id, f"❌ Sizda yetarli coin yo'q! Kamida {item['price']} coin kerak.", show_alert=True)
        return
        
    # Process order
    order_id = database.create_order(chat_id, reward_key, item["name"], item["price"])
    
    # Notify Admin
    admin_msg = (
        f"🚨 **Yangi Buyurtma!**\n\n"
        f"👤 Foydalanuvchi: {user['first_name']} (@{user['username'] if user['username'] else 'yo`q'})\n"
        f"🆔 Chat ID: `{chat_id}`\n"
        f"🎁 Mahsulot: {item['name']}\n"
        f"💰 Narxi: {item['price']} coin\n"
        f"📦 Buyurtma ID: #{order_id}"
    )
    for admin_id in config.ADMIN_IDS:
        try:
            bot.send_message(admin_id, admin_msg, parse_mode="Markdown")
        except Exception:
            pass
            
    bot.answer_callback_query(call.id, "🎉 Buyurtma muvaffaqiyatli qabul qilindi!", show_alert=True)
    
    success_text = (
        f"🎉 **Tabriklaymiz! Siz {item['name']} sotib oldingiz!**\n\n"
        f"💰 Narxi: {item['price']} coin hisobingizdan yechildi.\n"
        f"📦 Buyurtma ID: `#{order_id}`\n\n"
        "Tez orada adminlarimiz siz bilan bog'lanib, sovg'ani qanday olishni tushuntirishadi. Rahmat!"
    )
    bot.edit_message_text(success_text, chat_id, call.message.message_id, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "👥 Taklif Qilish")
def handle_referral(message):
    chat_id = message.chat.id
    bot_info = bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start={chat_id}"
    
    ref_text = (
        "👥 **Taklif qilish va tanga yig'ish!** 👥\n\n"
        "Do'stlaringizni botimizga taklif qiling! Har bir ro'yxatdan o'tgan do'stingiz uchun "
        "darhol **+50 coin** 🪙 hisobingizga qo'shiladi!\n\n"
        "🔗 **Sizning taklif havolangiz:**\n"
        f"`{ref_link}`\n\n"
        "_Havoladan nusxa olish uchun uning ustiga bosing va do'stlaringizga jo'nating!_"
    )
    bot.send_message(chat_id, ref_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "❓ Eco-Viktorina")
def handle_quiz_start(message):
    chat_id = message.chat.id
    today_str = date.today().isoformat()
    
    if database.check_quiz_taken(chat_id, today_str):
        bot.send_message(chat_id, "❌ **Siz bugungi viktorinani topshirib bo'lgansiz!**\nErtaga yangi savollar bilan qayta urinib ko'ring.", parse_mode="Markdown")
        return
        
    current_quiz[chat_id] = {"question_index": 0, "correct_count": 0}
    send_quiz_question(chat_id)

def send_quiz_question(chat_id):
    quiz_state = current_quiz.get(chat_id)
    if not quiz_state:
        return
        
    q_index = quiz_state["question_index"]
    if q_index >= len(config.QUIZ_QUESTIONS):
        # Quiz finished
        correct = quiz_state["correct_count"]
        score = correct * 2 # +2 coins per correct answer
        
        today_str = date.today().isoformat()
        database.log_quiz(chat_id, today_str, correct, score)
        if score > 0:
            database.add_coins(chat_id, score)
            
        finish_text = (
            "🏁 **Viktorina yakunlandi!**\n\n"
            f"✅ To'g'ri javoblar: {correct} / {len(config.QUIZ_QUESTIONS)}\n"
            f"💰 Qo'lga kiritilgan tangalar: **+{score} coin** 🪙\n\n"
            "Ertaga yana yangi viktorinada qatnashing!"
        )
        bot.send_message(chat_id, finish_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")
        current_quiz.pop(chat_id, None)
        return
        
    q = config.QUIZ_QUESTIONS[q_index]
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, option in enumerate(q["options"]):
        markup.add(
            types.InlineKeyboardButton(
                option,
                callback_data=f"quiz_ans_{idx}"
            )
        )
        
    bot.send_message(
        chat_id,
        f"❓ **{q_index + 1}-Savol:**\n\n{q['question']}",
        reply_markup=markup,
        parse_mode="Markdown"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("quiz_ans_"))
def handle_quiz_answer(call):
    chat_id = call.message.chat.id
    quiz_state = current_quiz.get(chat_id)
    
    if not quiz_state:
        bot.answer_callback_query(call.id, "Viktorina muddati tugagan.")
        return
        
    q_index = quiz_state["question_index"]
    q = config.QUIZ_QUESTIONS[q_index]
    
    selected_idx = int(call.data.split("_")[2])
    correct_idx = q["correct_index"]
    
    bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=None)
    
    if selected_idx == correct_idx:
        quiz_state["correct_count"] += 1
        feedback = f"✅ **To'g'ri!**\n\nℹ️ {q['explanation']}"
    else:
        feedback = f"❌ **Noto'g'ri!** (To'g'ri javob: {q['options'][correct_idx]})\n\nℹ️ {q['explanation']}"
        
    bot.send_message(chat_id, feedback, parse_mode="Markdown")
    
    # Proceed to next question
    quiz_state["question_index"] += 1
    send_quiz_question(chat_id)

@bot.message_handler(commands=['admin'])
def handle_admin(message):
    chat_id = message.chat.id
    if chat_id not in config.ADMIN_IDS:
        bot.send_message(chat_id, "⚠️ Siz admin emassiz!")
        return
        
    admin_text = (
        "👑 **Eco Sirdaryo Admin Paneli**\n\n"
        "Foydali buyruqlar:\n"
        "/orders - Barcha buyurtmalarni ko'rish\n"
        "/broadcast [matn] - Barcha foydalanuvchilarga xabar yuborish"
    )
    bot.send_message(chat_id, admin_text)

@bot.message_handler(commands=['orders'])
def handle_admin_orders(message):
    chat_id = message.chat.id
    if chat_id not in config.ADMIN_IDS:
        return
        
    # Get recent orders
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT o.*, u.first_name, u.username FROM orders o 
        JOIN users u ON o.user_id = u.user_id 
        ORDER BY o.id DESC LIMIT 20
    """)
    orders = cursor.fetchall()
    conn.close()
    
    if not orders:
        bot.send_message(chat_id, "Hozircha buyurtmalar yo'q.")
        return
        
    orders_text = "📦 **Oxirgi 20 ta buyurtma:**\n\n"
    for o in orders:
        orders_text += (
            f"🆔 ID: #{o['id']}\n"
            f"👤 Foydalanuvchi: {o['first_name']} (@{o['username'] if o['username'] else 'yo`q'})\n"
            f"🎁 Sovg'a: {o['item_name']}\n"
            f"💰 Narxi: {o['price']} coin\n"
            f"⚙️ Holati: {o['status']}\n"
            f"📅 Sana: {o['created_at'][:10]}\n\n"
        )
    bot.send_message(chat_id, orders_text, parse_mode="Markdown")

@bot.message_handler(commands=['broadcast'])
def handle_broadcast(message):
    chat_id = message.chat.id
    if chat_id not in config.ADMIN_IDS:
        return
        
    parts = message.text.split(" ", 1)
    if len(parts) < 2:
        bot.send_message(chat_id, "Matn kiriting. Namuna: `/broadcast Assalomu alaykum`", parse_mode="Markdown")
        return
        
    broadcast_text = parts[1]
    
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    conn.close()
    
    sent = 0
    failed = 0
    for u in users:
        try:
            bot.send_message(u['user_id'], broadcast_text)
            sent += 1
        except Exception:
            failed += 1
            
    bot.send_message(chat_id, f"📢 Broadcast yakunlandi.\n✅ Yuborildi: {sent}\n❌ Xatolik: {failed}")

if __name__ == "__main__":
    logger.info("Bot starting...")
    bot.infinity_polling()
