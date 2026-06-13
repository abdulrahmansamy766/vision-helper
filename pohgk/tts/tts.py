import io
import os
import asyncio
import winsound
from edge_tts import Communicate
from pydub import AudioSegment

# التحديد الصارم لملفات الـ ffmpeg من الفولدر الرئيسي
base_project_dir = r"F:\poh"
AudioSegment.converter = os.path.join(base_project_dir, "ffmpeg.exe")
AudioSegment.ffprobe = os.path.join(base_project_dir, "ffprobe.exe")

async def generate_audio_from_text(text_content, *args, **kwargs):
    """
    دالة تنطق مباشرة من السبيكر في الميموري عبر winsound في Thread مستقل لتفادي الكراش.
    """
    if not text_content or not text_content.strip():
        return

    # استخراج الـ voice_rate
    voice_rate = "+0%"
    for arg in args:
        if isinstance(arg, str) and (arg.startswith("+") or arg.startswith("-") or arg.endswith("%")):
            voice_rate = arg
    if "voice_rate" in kwargs:
        voice_rate = kwargs["voice_rate"]

    voice_name = "ar-EG-SalmaNeural"
    print(f"🔊 [TTS] جاري تشغيل الرد مباشرة من السبيكر بسرعة ({voice_rate})...")

    try:
        # 1. استقبال الصوت كـ Bytes من edge_tts
        communicate = Communicate(text=text_content, voice=voice_name, rate=voice_rate)
        audio_bytes = b""

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_bytes += chunk["data"]

        if not audio_bytes:
            print("⚠️ لم يتم استقبال أي بيانات صوتية من السيرفر.")
            return

        # 2. فك التشفير باستخدام pydub في الميموري
        audio_stream = io.BytesIO(audio_bytes)
        sound = AudioSegment.from_file(audio_stream, format="mp3")

        duration_sec = len(sound) / 1000.0
        print(f"🎵 طول المقطع الصوتي المستخرج في الميموري: {duration_sec} ثانية")

        # 3. التحويل لـ WAV جوه الميموري فوراً
        wav_buffer = io.BytesIO()
        sound.export(wav_buffer, format="wav")
        wav_data = wav_buffer.getvalue()

        # 4. النطق الفوري في Thread مستقل تماماً عشان الأبلكيشن مايقفش
        # تشغيل صريح ومتوافق مع كارت الصوت والويندوز
        def play():
            winsound.PlaySound(wav_data, winsound.SND_MEMORY)

        await asyncio.to_thread(play)
        print("✅ تم النطق المباشر من السبيكر بنجاح التام الحين.")

    except Exception as e:
        print(f"⚠️ خطأ TTS المباشر: {e}")
