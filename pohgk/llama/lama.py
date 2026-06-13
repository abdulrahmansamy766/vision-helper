from ollama import AsyncClient

async def classify_request(user_text):
    system_instruction = """أنت مصنف لتطبيق مكفوفين. اقرأ الجملة ورجع كلمة واحدة فقط:
- أكل، طبخ، وجبات -> food
- قراءة كتاب، يافطة، ورق -> text
- لبس، ألوان، تنسيق -> clothes
- فلوس، عملات -> money
- غير ذلك -> general"""
    try:
        response = await AsyncClient().generate(
            model='llama3',
            prompt=f"{system_instruction}\n\nالجملة: '{user_text}'\nالتصنيف:"
        )
        return response['response'].strip().lower()
    except:
        return "general"
