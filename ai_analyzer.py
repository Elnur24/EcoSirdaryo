import io
import logging
from PIL import Image
import config

logger = logging.getLogger(__name__)

# Try to import google-generativeai. If not available, we will gracefully handle it.
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

def classify_trash_image(image_bytes):
    """
    Analyzes image bytes and returns a dictionary:
    {
        "success": True/False,
        "type": "shisha" | "qogoz" | "plastik" | "konserva" | "other",
        "confidence": float,
        "explanation": str
    }
    """
    if not HAS_GEMINI or not config.GEMINI_API_KEY or config.GEMINI_API_KEY == "YOUR_GEMINI_API_KEY" or config.GEMINI_API_KEY == "":
        logger.info("Gemini API not configured or library missing. Falling back to manual selection.")
        return {
            "success": False,
            "error_type": "no_api_key",
            "explanation": "Gemini AI yoqilmagan. Iltimos, chiqindi turini tanlang:"
        }
        
    try:
        genai.configure(api_key=config.GEMINI_API_KEY)
        
        # We use gemini-1.5-flash or gemini-2.5-flash. gemini-1.5-flash is stable and widely available.
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        image = Image.open(io.BytesIO(image_bytes))
        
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
        
        response = model.generate_content([prompt, image])
        text = response.text.strip()
        
        # Clean markdown code block wraps if present
        if text.startswith("```json"):
            text = text[7:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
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
        logger.error(f"Error classifying image: {e}")
        return {
            "success": False,
            "error_type": "api_error",
            "explanation": f"AI tahlilida xatolik yuz berdi: {str(e)}"
        }
