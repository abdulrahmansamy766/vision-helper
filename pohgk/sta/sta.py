import sqlite3
import os
import asyncio
import re
from stt.stt import speech_to_text
from llama.lama import classify_request
from tf.tf import analyze_food_or_text
from thf.thf import analyze_clothes_money_or_general
from tts.tts import generate_audio_from_text

DB_PATH = "assistant_memory.db"


# دالة تسوية الحروف العربية لجعل المقارنة مرنة جداً وتتخطى أخطاء الحروف الطفيفة
def normalize_arabic(text):
    if not text:
        return ""
    text = text.strip().lower()
    # إزالة علامات الترقيم والنقاط تماماً
    text = re.sub(r'[.\u0640،؟?_+\-*/()!@#$%^&]', '', text)
    # توحيد الألفات بجميع أشكالها إلى ألف عادية
    text = re.sub(r'[أإآ]', 'ا', text)
    # توحيد التاء المربوطة والهاء في آخر الكلمة
    text = re.sub(r'ة', 'ه', text)
    # توحيد الياء والملحقات
    text = re.sub(r'ى', 'ي', text)
    return text.strip()


# دالة سريعة للتأكد من إن الجدول جاهز في قاعدة البيانات
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT UNIQUE,
            ai_reply TEXT
        )
    """)
    conn.commit()
    conn.close()


# تشغيل إنشاء قاعدة البيانات فوراً
init_db()


# 1️⃣ خط المعالجة للزرار الأول المحمي بالكامل من المنبع (بدون توليد ملفات صوت للرد)
async def run_blind_assistant_pipeline(audio_path, image_path, voice_rate="+0%"):
    print("\n🚀 [الباك إند] بدء معالجة طلب الكفيف...")

    try:
        # 1. محاولة تحويل الصوت لنص
        user_text = speech_to_text(audio_path)

        # لو الـ STT راجع بـ None أو فيه إيرور الكوتة خلصت
        if not user_text or "خطأ" in user_text:
            ai_response = "عذراً، السيرفر مشغول حالياً بسبب الضغط، يرجى إعادة المحاولة بعد قليل."
            await generate_audio_from_text(ai_response, voice_rate)
            return ai_response, "error"

        # 2. تصنيف الطلب
        feature = await classify_request(user_text)

        # 3. معالجة الصورة بناءً على التصنيف
        if feature in ["food", "text"]:
            ai_response = analyze_food_or_text(image_path, feature)
        else:
            ai_response = analyze_clothes_money_or_general(image_path, feature)

        # 4. النطق المباشر من السبيكر في الميموري
        await generate_audio_from_text(ai_response, voice_rate)
        return ai_response, feature

    except Exception as e:
        # حماية شاملة لو أي خطأ (429 أو 503) حصل في أي مكان جوه الـ Pipeline
        print(f"⚠️ [الباك إند] تم اقتناص خطأ الـ API بنجاح: {e}")
        ai_response = "عذراً، السيرفر مشغول حالياً، يرجى إعادة المحاولة بعد قليل."
        await generate_audio_from_text(ai_response, voice_rate)
        return ai_response, "error"


# 2️⃣ خط المعالجة للزرار الثاني (المتابعة والأسئلة التفصيلية) - بدون تغيير
async def run_followup_pipeline(audio_path, image_path, last_feature, output_mp3="followup_response.mp3",
                                voice_rate="+0%"):
    print("\n🔄 [الباك إند - متابعة] بدء معالجة السؤال التفصيلي...")
    user_question = speech_to_text(audio_path)

    if last_feature in ["food", "text"]:
        ai_response = analyze_food_or_text(image_path, feature=last_feature, custom_prompt=user_question)
    else:
        ai_response = analyze_clothes_money_or_general(image_path, feature=last_feature, custom_prompt=user_question)

    await generate_audio_from_text(ai_response, output_mp3, voice_rate)
    return ai_response


# 3️⃣ حفظ الرد جوه الداتا بيز بعد التسوية والنرمزة الصارمة للحروف
def save_response_with_keyword(keyword, ai_reply):
    if not keyword:
        return False

    clean_keyword = normalize_arabic(keyword)

    # حماية: لو الكلمة فاضية، أو فيها "خطا"، أو طويلة جداً (أكتر من 4 كلمات) يبقى ده هلس ونرفض حفظه
    if not clean_keyword or "خطا" in clean_keyword or len(clean_keyword.split()) > 4:
        print(f"⚠️ [الباك إند] تم رفض حفظ الكلمة لعدم صلاحيتها: '{clean_keyword}'")
        return False

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO memory (keyword, ai_reply) 
            VALUES (?, ?)
        """, (clean_keyword, ai_reply))
        conn.commit()
        conn.close()
        print(f"💾 [الباك إند] تم حفظ الرد بنجاح للكلمة: '{clean_keyword}'")
        return True
    except Exception as e:
        print(f"⚠️ خطأ أثناء الحفظ في الداتا بيز: {e}")
        return False


# 4️⃣ البحث في الداتا بيز مع طباعة تقرير الفحص لمعرفة سبب عدم المطابقة
async def run_retrieve_history_pipeline(audio_path, output_mp3="response.mp3", voice_rate="+0%"):
    print("\n🔁 [الباك إند - ذاكرة] جاري استخراج الكلمة المفتاحية من الصوت...")
    keyword = speech_to_text(audio_path)
    print(f"🔑 الكلمة المفتاحية الخام من الـ STT الحين هي: '{keyword}'")

    clean_keyword = normalize_arabic(keyword)
    print(f"🧹 الكلمة المبحوث عنها بعد التسوية: '{clean_keyword}'")

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # 🔴 حركة فحص: هنجيب كل الكلمات المتسيفة في الداتا بيز الحين ونطبعها عشان نشوفها بعنينا
        cursor.execute("SELECT keyword FROM memory")
        all_keys = cursor.fetchall()
        print(f"🗄️ الكلمات الموجودة فعلياً داخل الداتا بيز الحين هي: {[k[0] for k in all_keys]}")

        # البحث الفعلي
        cursor.execute("SELECT ai_reply FROM memory WHERE keyword LIKE ?", (f"%{clean_keyword}%",))
        result = cursor.fetchone()
        conn.close()

        if result:
            stored_reply = result[0]
            print(f"📖 [نجاح] تم العثور على الوصف: {stored_reply}")
            await generate_audio_from_text(stored_reply, output_mp3, voice_rate)
            return stored_reply, clean_keyword
        else:
            print(f"🔍 [فشل] لم نجد تطابق للكلمة '{clean_keyword}' مع الداتا بيز.")
            return None, clean_keyword
    except Exception as e:
        print(f"⚠️ خطأ أثناء القراءة من الداتا بيز: {e}")
        return None, clean_keyword
