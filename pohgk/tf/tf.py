import os
from PIL import Image
from google import genai
from google.genai import types

# نفس المفتاح الكامل لتوحيد الكوتا والصلاحيات
API_KEY = "AQ.Ab8RN6Lg6Tt5Ak6n017Vr_8O8KfXyGgeWLpkLyKXM55VN9DFLg"
client = genai.Client(api_key=API_KEY)

def analyze_food_or_text(image_path, feature, custom_prompt=None):
    if not os.path.exists(image_path):
        return f"خطأ: ملف الصورة غير موجود: {image_path}"

    if custom_prompt:
        system_prompt = (
            "أنت مساعد ذكي للمكفوفين. قدامك صورة للمشهد الحالي، والمستخدم بيسألك سؤال محدد عنها.\n"
            "مهمتك: جاوب على سؤال المستخدم بدقة وبلهجة مصرية بسيطة ومباشرة.\n"
            "⚠️ شرط حرج: جاوب على قد السؤال بالظبط باختصار شديد في سطرين أو ثلاثة كحد أقصى، وبدون أي مقدمات."
        )
        final_user_prompt = f"السؤال: {custom_prompt}"
    else:
        if feature == "food":
            prompt = "- لو في أطعمة أو مأكولات: اوصفها in two lines."
        elif feature == "text":
            prompt = "- لو في نصوص أو كتابة (Text): اقرأ النص بدقة في سطرين."
        else:
            return "خطأ: هذا الموديل مخصص للأكل والنصوص فقط."

        system_prompt = f"أنت مساعد ذكي للمكفوفين وظيفتك تحليل الصور بدقة وسرعة وبلهجة مصرية بسيطة ومباشرة.\nحلل الصورة وقولي بس اللي موجود فيها:\n{prompt}\nمهم جداً: اللي مش موجود في الصورة متذكروش خالص."
        final_user_prompt = "حلل المشهد الحالي بناءً على القواعد المحددة لك."

    print("📸 [Vision Model 1] تشغيل Gemini 2.5 Flash بالـ SDK الجديدة...")
    img = Image.open(image_path)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[img, final_user_prompt],
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.2,
            max_output_tokens=800
        )
    )
    return response.text
