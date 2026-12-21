"""WG-05: Urdu for the text the gateway writes for shoppers (size reasons, photo notes and widget errors).

The widget sends Accept-Language; "ur..." means Urdu, anything else English. Size reasons are returned in both
languages so the shopper can switch language without measuring again. Numbers and size labels stay in Western
digits and Latin letters inside the Urdu sentences.
"""
from typing import Optional

LANGS = ("en", "ur")


def lang_of(accept_language: Optional[str]) -> str:
    first = (accept_language or "").split(",")[0].strip().lower()
    return "ur" if first.startswith("ur") else "en"


# Measurement names as they appear before "کی پیمائش" ("the measurement of ...").
DIM_UR = {"chest": "سینے", "waist": "کمر", "hip": "کولہوں", "shoulder": "کندھوں"}
CM_UR = "سینٹی میٹر"
FIT_UR = {"SLIM": "تنگ", "LOOSE": "ڈھیلی"}
FEEL_UR = {"snug": "تنگ", "loose": "ڈھیلا"}


def ltr(text: str) -> str:
    """Keeps a number run like "80–88" or "18+" in reading order inside right-to-left Urdu (Unicode isolates)."""
    return f"\u2066{text}\u2069"

NO_CHART_UR = ("اس اسٹور نے ابھی سائز چارٹ شامل نہیں کیا، اس لیے ہم سائز تجویز نہیں کر سکتے۔ "
               "اسٹور کی سائز گائیڈ سے موازنے کے لیے یہ رہی آپ کی اندازاً پیمائش۔")


def reason_main_ur(kind: str, dim: str, value: str, size: str, lo: str, hi: str) -> str:
    """kind: below_chart, above_chart, inside, just_below or just_above."""
    size = ltr(size)  # keeps labels like 3-4Y or UK 10 in order inside Urdu
    m = f"{DIM_UR[dim]} کی {'اندازاً ' if kind in ('below_chart', 'above_chart') else ''}پیمائش ({value} {CM_UR})"
    rng = f"({ltr(f'{lo}–{hi}')} {CM_UR})"
    return {
        "below_chart": f"{m} اس برانڈ کے سب سے چھوٹے سائز {size} {rng} سے کم ہے، اس لیے {size} ہی سب سے قریبی سائز ہے۔",
        "above_chart": (f"{m} اس برانڈ کے سب سے بڑے سائز {size} {rng} سے زیادہ ہے، "
                        f"اس لیے {size} ہی سب سے قریبی سائز ہے۔"),
        "inside": f"{m} اس برانڈ کے سائز {size} کی حد {rng} کے اندر ہے۔",
        "just_below": f"{m} اس برانڈ کے سائز {size} کی حد {rng} سے تھوڑی کم ہے۔",
        "just_above": f"{m} اس برانڈ کے سائز {size} کی حد {rng} سے تھوڑی زیادہ ہے۔",
    }[kind]


def reason_other_ur(dim: str, value: str, size: str, lo: str, hi: str, feel: str) -> str:
    size = ltr(size)  # keeps labels like 3-4Y or UK 10 in order inside Urdu
    return (f"{DIM_UR[dim]} کی پیمائش ({value} {CM_UR}) سائز {size} کی حد ({ltr(f'{lo}–{hi}')} {CM_UR}) سے باہر ہے، "
            f"اس لیے یہ وہاں {FEEL_UR[feel]} محسوس ہو سکتا ہے۔")


def reason_fit_ur(fit: str) -> str:
    return f"ہم نے آپ کی پسندیدہ {FIT_UR[fit]} فٹنگ کا خیال رکھا ہے۔"


def alternative_ur(size: str, roomier: bool) -> str:
    size = ltr(size)  # keeps labels like 3-4Y or UK 10 in order inside Urdu
    return (f"آپ {size} کے بھی قریب ہیں — کھلی فٹنگ کے لیے اسے منتخب کریں۔" if roomier
            else f"آپ {size} کے بھی قریب ہیں — جسم کے ساتھ زیادہ فٹ رہنے کے لیے اسے منتخب کریں۔")


# Photo problems from the measurement service, by code (services/measurement/app/photo.py).
PHOTO_PROBLEM_UR = {
    "unreadable": "ہم یہ تصویر نہیں کھول سکے۔",
    "no_person": "تصویر میں کوئی فرد نظر نہیں آیا۔",
    "many_people": "تصویر میں ایک سے زیادہ افراد ہیں۔",
    "too_small": "تصویر میں آپ پیمائش کے لیے بہت چھوٹے نظر آ رہے ہیں۔",
    "not_front": "سامنے کی تصویر میں آپ کا رخ کیمرے کی طرف ہونا چاہیے۔",
    "not_side": "سائیڈ کی تصویر میں آپ کو کیمرے کی طرف سائیڈ سے کھڑا ہونا چاہیے۔",
    "outline": "ہم آپ کا خاکہ واضح طور پر نہیں دیکھ سکے۔ سادہ پس منظر آزمائیں۔",
    "not_full_body": "تصویر میں سر سے پاؤں تک آپ کا پورا جسم ہونا چاہیے۔",
    "feet": "ہم نہیں دیکھ سکے کہ آپ کے پاؤں کہاں ختم ہوتے ہیں۔ سادہ فرش پر، چیزوں سے دور کھڑے ہوں۔",
    "measure": "ہم آپ کا خاکہ ناپ نہیں سکے۔ فٹ کپڑے پہنیں اور بازو جسم سے تھوڑا دور رکھیں۔",
}
DISAGREE_UR = ("آپ کی تصویر اور آپ کے قد اور وزن سے بہت مختلف نتائج آئے، عموماً ڈھیلے کپڑوں کی وجہ سے، "
               "اس لیے ہم نے آپ کا قد اور وزن استعمال کیا۔")


def photo_note_ur(code: Optional[str], english: Optional[str]) -> Optional[str]:
    """The measurement service's note in Urdu; the English note if the code is unknown."""
    if not code:
        return english
    if code == "disagree":
        return DISAGREE_UR
    where, _, problem = code.partition(":")
    text = PHOTO_PROBLEM_UR.get(problem)
    if text is None:
        return english
    return f"ہم نے صرف آپ کی سامنے کی تصویر استعمال کی: {text}" if where == "side" else text


# Widget error messages (HTTPException details on /v1/widget/*). The widget words 401 and 409 itself.
ERRORS_UR = {
    "Publishable key missing.": "SmartFit اس اسٹور پر ابھی دستیاب نہیں۔",
    "Invalid or revoked publishable key.": "SmartFit اس اسٹور پر ابھی دستیاب نہیں۔",
    "Origin not allowed for this key.": "SmartFit اس اسٹور پر ابھی دستیاب نہیں۔",
    "Only adults (18+) can give consent.": "صرف بالغ افراد (\u206618+\u2069) رضامندی دے سکتے ہیں۔",
    "Consent missing or expired. Please restart from the 18+ check.":
        "آپ کی رضامندی کی مدت ختم ہو گئی ہے۔ براہِ کرم \u206618+\u2069 کی تصدیق سے دوبارہ شروع کریں۔",
    "A profile was already saved for this consent.": "اس رضامندی کے لیے معلومات پہلے ہی محفوظ ہو چکی ہیں۔",
    "Session missing or expired. Please restart from the 18+ check.":
        "آپ کا سیشن ختم ہو گیا ہے۔ براہِ کرم \u206618+\u2069 کی تصدیق سے دوبارہ شروع کریں۔",
    "Size chart not found for this store.": "اس اسٹور کا یہ سائز چارٹ نہیں ملا۔",
    "No measurements for this visit yet.": "اس وزٹ میں ابھی کوئی پیمائش نہیں ہوئی۔",
    "Consent missing or expired. Please start again from the 18+ check.":
        "آپ کی رضامندی کی مدت ختم ہو گئی ہے۔ براہِ کرم \u206618+\u2069 کی تصدیق سے دوبارہ شروع کریں۔",
    "Sizing is busy right now. Please try again in a moment.":
        "اس وقت سائزنگ مصروف ہے۔ براہِ کرم تھوڑی دیر میں دوبارہ کوشش کریں۔",
    "Please send a JPEG, PNG or WebP photo.": "براہِ کرم JPEG، PNG یا WebP تصویر بھیجیں۔",
    "Photo is larger than 5 MB.": "تصویر 5 MB سے بڑی ہے۔",
}


def error_ur(detail: str) -> str:
    return ERRORS_UR.get(detail, detail)


def too_many(retry_after: int, lang: str) -> str:
    if lang == "ur":
        wait = f"تقریباً {retry_after} سیکنڈ" if retry_after > 1 else "ایک لمحہ"
        return f"مختصر وقت میں بہت زیادہ کوششیں ہو گئیں۔ براہِ کرم {wait} انتظار کر کے دوبارہ کوشش کریں۔"
    wait = f"about {retry_after} seconds" if retry_after > 1 else "a moment"
    return f"Too many tries in a short time. Please wait {wait} and try again."
