import os
from google import genai
from google.genai import types

# المفتاح الكامل والصحيح لمنع إيرور 400
API_KEY = "AQ.Ab8RN6Lg6Tt5Ak6n017Vr_8O8KfXyGgeWLpkLyKXM55VN9DFLg"
client = genai.Client(api_key=API_KEY)


def speech_to_text(audio_file_path):
    """
    دالة تحويل الصوت إلى نص المتوافقة بالكامل مع الـ SDK الجديدة
    """
    if not os.path.exists(audio_file_path):
        return f"خطأ: الملف الصوتي غير موجود: {audio_file_path}"

    model_id = "gemini-2.5-flash"
    print("☁️ [STT] جاري رفع ملف الصوت باستخدام المفتاح الجديد...")

    try:
        # 1. رفع ملف الصوت للسيرفر بسلام
        audio_file = client.files.upload(file=audio_file_path)

        # 2. برومبت مباشر ومفهوم تماماً للموديل كـ system_instruction
        system_prompt = (
            "You are a precise speech to text system. Listen to the audio and write exactly the spoken words "
            "in their original language (Arabic or English) without any extra explanation or intro."
        )

        # 3. إرسال الطلب
        response = client.models.generate_content(
            model=model_id,
            contents=audio_file,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.1,
            )
        )

        # 4. تنظيف وحذف الملف من السيرفر فوراً
        try:
            client.files.delete(name=audio_file.name)
        except:
            pass

        # 🛡️ حماية شاملة ضد الـ NoneType: نتأكد أولاً إن فيه نص رجع فعلياً
        if response and response.text:
            result_text = response.text.strip()

            # لو الموديل كتب كلام كتير أو كرر البرومبت، بنهندله
            if "listen to the audio" in result_text.lower() or len(result_text) > 50:
                return "خطأ في ترجمة الصوت"

            return result_text
        else:
            print("⚠️ تحذير: استجابة الموديل فارغة.")
            return "صوت غير واضح"

    except Exception as e:
        print(f"⚠️ خطأ أثناء الاتصال بجيميني في الـ STT: {e}")
        return "خطأ في ترجمة الصوت"
