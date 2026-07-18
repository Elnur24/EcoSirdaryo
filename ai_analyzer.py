import io
import logging
import base64
import config

logger = logging.getLogger(__name__)

# Try to import groq. If not available, we will gracefully handle it.
try:
    from groq import Groq
    HAS_GROQ = True
except ImportError:
    HAS_GROQ = False

def classify_trash_image(image_bytes):
    """
    Analyzes image bytes using Groq Vision API and returns a dictionary:
    {
        "success": True/False,
        "type": "shisha" | "qogoz" | "plastik" | "konserva" | "other",
        "explanation": str
    }
    """
    if not HAS_GROQ or not config.GROQ_API_KEY or config.GROQ_API_KEY == "":
        logger.info("Groq API not configured or library missing. Falling back to manual selection.")
        return {
            "success": False,
            "error_type": "no_api_key",
            "explanation": "Groq AI yoqilmagan. Iltimos, chiqindi turini tanlang:"
        }
        
    try:
        client = Groq(api_key=config.GROQ_API_KEY)
        
        # Base64 encode the image
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        prompt = (
            "Siz Eco Sirdaryo botining aqlli AI yordamchisiz. Rasmda qanday turdagi chiqindi borligini aniqlang.\n"
            "Faqat quyidagi 5 ta turdan birini tanlang:\n"
            "1. 'shisha' (shisha butilkalar, bankalar, shisha siniqlari)\n"
            "2. 'qogoz' (karton, qog'oz, kitoblar, gazetalar)\n"
            "3. 'plastik' (plastik butilkalar, idishlar, paketlar)\n"
            "4. 'konserva' (metall, tunuka bankalar, alyumin idishlar)\n"
            "5. 'other' (chiqindi emas, yoki boshqa turdagi chiqindi, yoki odamlar, hayvonlar, tabiat rasmlari)\n\n"
            "Javobingizni quyidagi JSON formatida qaytaring, boshqa hech qanday qo'shimcha matn yozmang:\n"
            "{\n"
            "  \"type\": \"shisha|qogoz|plastik|konserva|other\",\n"
            "  \"explanation_uz\": \"Qisqacha o'zbek tilida rasmda nima ko'ringanini tushuntiring (maksimal 1-2 gap).\"\n"
            "}"
        )
        
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                            },
                        },
                    ],
                }
            ],
            model=config.GROQ_MODEL,
            response_format={"type": "json_object"},
        )
        
        text = chat_completion.choices[0].message.content.strip()
        
        import json
        result = json.loads(text)
        
        allowed_types = ["shisha", "qogoz", "plastik", "konserva", "other"]
        trash_type = result.get("type", "other").lower()
        if trash_type not in allowed_types:
            trash_type = "other"
            
        return {
            "success": True,
            "type": trash_type,
            "explanation": result.get("explanation_uz", "Rasm tahlil qilindi.")
        }
        
    except Exception as e:
        logger.error(f"Error classifying image with Groq: {e}")
        return {
            "success": False,
            "error_type": "api_error",
            "explanation": f"Groq AI tahlilida xatolik yuz berdi: {str(e)}"
        }
