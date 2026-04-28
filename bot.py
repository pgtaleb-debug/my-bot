import logging
import requests
import io
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

# --- بياناتك ---
TOKEN = '8602698311:AAGUF7bPpIDxjff1FP4URLLsWhTn4x1oWIU'
SIGHTENGINE_USER = '35303565'
SIGHTENGINE_SECRET = 'TfhjBdRH6FMwHZEGvoGXJmyv6TEVNLyB'

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

async def check_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    file_id = None
    msg = update.message

    try:
        # 1. فحص الصور، الفيديو، والمتحركات
        if msg.photo:
            file_id = msg.photo[-1].file_id
        elif msg.animation:
            file_id = msg.animation.file_id
        elif msg.video:
            file_id = msg.video.file_id
            
        # 2. حل مشكلة الملصقات الجذري
        elif msg.sticker:
            # نحاول جلب المعاينة بأكثر من طريقة لتجنب الـ AttributeError
            if hasattr(msg.sticker, 'thumbnail') and msg.sticker.thumbnail:
                file_id = msg.sticker.thumbnail.file_id
            elif hasattr(msg.sticker, 'thumb') and msg.sticker.thumb:
                file_id = msg.sticker.thumb.file_id
            else:
                # إذا كان ملصقاً ثابتاً ولا توجد معاينة، نأخذ الملف الأصلي
                file_id = msg.sticker.file_id

        if not file_id:
            return

        # جلب الملف وتحميله للفحص
        file = await context.bot.get_file(file_id)
        file_bytearray = await file.download_as_bytearray()
        
        files = {'media': io.BytesIO(file_bytearray)}
        data = {
            'models': 'nudity-2.0',
            'api_user': SIGHTENGINE_USER,
            'api_secret': SIGHTENGINE_SECRET
        }
        
        response = requests.post('https://api.sightengine.com/1.0/check.json', files=files, data=data, timeout=30)
        result = response.json()

        if result.get('status') == 'success':
            nudity = result.get('nudity', {})
            # حساسية عالية جداً لكشف الملصقات
            if any(value > 0.3 for value in [nudity.get('sexual_activity', 0), 
                                             nudity.get('sexual_display', 0), 
                                             nudity.get('erotica', 0)]):
                
                await msg.delete()
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=f"🚫 تم حذف محتوى غير لائق من {update.effective_user.first_name}."
                )
    except Exception as e:
        # طباعة الخطأ في الـ Terminal لنعرف ما يحدث دون توقف البرنامج
        logging.error(f"حدث خطأ: {e}")

def main():
    # استخدام الـ Builder بشكل صحيح لتجنب التنبيهات
    application = Application.builder().token(TOKEN).read_timeout(60).connect_timeout(60).build()

    content_filter = (filters.PHOTO | filters.VIDEO | filters.ANIMATION | filters.Sticker.ALL)
    application.add_handler(MessageHandler(content_filter, check_content))

    print("🛡️ البوت يعمل الآن ويراقب كل أنواع الميديا والملصقات...")
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()
