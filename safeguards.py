"""Conservative safeguards; not a comprehensive hazard detector."""
import re
from io import BytesIO
from PIL import Image, ImageOps

MAX_TEXT = 3000
MAX_IMAGE = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000
HAZARDS = re.compile(r"\b(sparks?|sparking|smoke|fire|burning smell|gas leak|smell of gas|electric shock|electrical shock|live wire|exposed wires?|flooding|burst pipe|water near (?:an? )?(?:socket|outlet|switchboard)|chingaari|chingari|dhua[nm]?|karant|current lag|gas ki smell)\b|चिंगारी|धुआं|धुआँ|करंट|आग|गैस लीक", re.I)
PRIVATE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\w)(?:\+91[\s-]?)?[6-9]\d{9}(?!\w)|(?<!\d)\d{4}[ -]\d{4}[ -]\d{4}(?!\d)")

def check_safety(text, model_hazard=False):
    return bool(model_hazard or HAZARDS.search(text))

def clean_text(text):
    return PRIVATE.sub('[redacted]', text.strip())

def prepare_image(data):
    if not data or len(data) > MAX_IMAGE:
        raise ValueError('Use a JPG or PNG image under 5 MB.')
    try:
        with Image.open(BytesIO(data)) as im:
            if im.format not in ('JPEG', 'PNG') or im.width * im.height > MAX_PIXELS:
                raise ValueError('Use JPG or PNG with at most 16 megapixels.')
            im = ImageOps.exif_transpose(im).convert('RGB')
            im.thumbnail((1600, 1600))
            out = BytesIO()
            im.save(out, format='JPEG', quality=85)
            return out.getvalue()
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Unable to read this image. Please use JPG or PNG.') from exc
