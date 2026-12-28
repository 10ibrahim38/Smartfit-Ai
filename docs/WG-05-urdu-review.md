# WG-05: Urdu text for review

The widget's Urdu text is a first draft. A team member who is a native Urdu speaker should check every row before this story is merged.

**How to review**
- Read each Urdu row. Write "OK", or the corrected Urdu, in the last column.
- `{1}`, `{2}`, `{size}`, `{value}` and similar are placeholders. The widget fills them with a number, a size label or a store name. Keep them in the corrected text.
- Numbers stay in Western digits (0–9), and size labels stay in Latin letters (S, M, L). The team decided this.
- Keep sentences short. They appear on a phone screen.
- Where the corrections go: widget text in `apps/widget/src/i18n.ts` (the `ur` object), server text in `apps/api/app/i18n.py`.

## 1. Widget screens (193 rows)

| # | Key | English | Urdu (draft) | OK / correction |
|---|---|---|---|---|
| 1 | `langName` | English | اردو | |
| 2 | `langSwitch` | Language | زبان | |
| 3 | `launch` | Try It On | پہن کر دیکھیں | |
| 4 | `forStore` | for {1} | {1} کے لیے | |
| 5 | `close` | Close | بند کریں | |
| 6 | `stepOf` | Step {1} of {2} | مرحلہ {1} از {2} | |
| 7 | `netError` | Could not reach SmartFit. Please try again. | SmartFit سے رابطہ نہیں ہو سکا۔ براہِ کرم دوبارہ کوشش کریں۔ | |
| 8 | `saving` | Saving… | محفوظ ہو رہا ہے… | |
| 9 | `continue` | Continue | جاری رکھیں | |
| 10 | `backToProduct` | Back to the product | پروڈکٹ پر واپس جائیں | |
| 11 | `consentExpired` | Your consent has expired. Please start again from the 18+ check. | آپ کی رضامندی کی مدت ختم ہو گئی ہے۔ براہِ کرم 18+ کی تصدیق سے دوبارہ شروع کریں۔ | |
| 12 | `sessionExpired` | Your session has expired. Please start again from the 18+ check. | آپ کا سیشن ختم ہو گیا ہے۔ براہِ کرم 18+ کی تصدیق سے دوبارہ شروع کریں۔ | |
| 13 | `adultsOnly` | Adults only · 18+ | صرف بالغ افراد · 18+ | |
| 14 | `ageTitle` | Before we find your fit | آپ کا سائز معلوم کرنے سے پہلے | |
| 15 | `ageText` | SmartFit uses your body measurements to suggest your size. To protect young people, it can only be used by shoppers aged 18 or over. | SmartFit آپ کے جسم کی پیمائش سے آپ کا سائز تجویز کرتا ہے۔ کم عمر افراد کے تحفظ کے لیے اسے صرف 18 سال یا اس سے زیادہ عمر کے خریدار استعمال کر سکتے ہیں۔ | |
| 16 | `imAdult` | I’m 18 or older | میری عمر 18 سال یا زیادہ ہے | |
| 17 | `imMinor` | I’m under 18 | میری عمر 18 سال سے کم ہے | |
| 18 | `kidsNote` | Shopping for a child? Kids’ sizing without photos is coming soon. We never take photos of children. | بچے کے لیے خریداری کر رہے ہیں؟ تصویر کے بغیر بچوں کی سائزنگ جلد آ رہی ہے۔ ہم کبھی بچوں کی تصویر نہیں لیتے۔ | |
| 19 | `minorTitle` | SmartFit is for adults only | SmartFit صرف بالغ افراد کے لیے ہے | |
| 20 | `minorText` | Sorry, you need to be 18 or over to use SmartFit. Nothing has been saved. You can keep shopping and use the store’s size chart. | معذرت، SmartFit استعمال کرنے کے لیے آپ کی عمر 18 سال یا زیادہ ہونی چاہیے۔ کچھ بھی محفوظ نہیں کیا گیا۔ آپ خریداری جاری رکھ سکتے ہیں اور اسٹور کا سائز چارٹ دیکھ سکتے ہیں۔ | |
| 21 | `consentTitle` | How should we size you? | ہم آپ کا سائز کیسے معلوم کریں؟ | |
| 22 | `consentIntro` | Choose how SmartFit measures you. You can switch to another option later. | منتخب کریں کہ SmartFit آپ کی پیمائش کیسے کرے۔ آپ بعد میں دوسرا طریقہ بھی چن سکتے ہیں۔ | |
| 23 | `howToMeasure` | How to measure | پیمائش کا طریقہ | |
| 24 | `optCamera[1]` | Scan with camera | کیمرے سے اسکین کریں | |
| 25 | `optCamera[2]` | Guided, about 30 seconds. Video never leaves your device. | رہنمائی کے ساتھ، تقریباً 30 سیکنڈ۔ ویڈیو آپ کے آلے سے باہر نہیں جاتی۔ | |
| 26 | `optUpload[1]` | Upload a photo | تصویر اپ لوڈ کریں | |
| 27 | `optUpload[2]` | Full-body, front-facing photo from your gallery. | اپنی گیلری سے سر سے پاؤں تک، سامنے سے لی گئی تصویر۔ | |
| 28 | `optNone[1]` | No photo | بغیر تصویر | |
| 29 | `optNone[2]` | Use height, weight and fit preference only. | صرف قد، وزن اور پسندیدہ فٹنگ سے۔ | |
| 30 | `optKids[1]` | Sizing for my child | میرے بچے کا سائز | |
| 31 | `optKids[2]` | Kids’ wear by age, height and weight. No photos. | عمر، قد اور وزن سے بچوں کے کپڑے۔ کوئی تصویر نہیں۔ | |
| 32 | `comingSoon` | Coming soon | جلد آ رہا ہے | |
| 33 | `agree (yes)` | I agree to temporary processing of my measurements and photos. | مجھے اپنی پیمائش اور تصاویر کی عارضی پروسیسنگ منظور ہے۔ | |
| 34 | `agree (no)` | I agree to temporary processing of my measurements. | مجھے اپنی پیمائش کی عارضی پروسیسنگ منظور ہے۔ | |
| 35 | `agreeSmall` | Stored only for this session and not linked to your name. No face recognition. | صرف اسی سیشن کے لیے محفوظ، آپ کے نام سے منسلک نہیں۔ چہرے کی شناخت نہیں کی جاتی۔ | |
| 36 | `agreeSmallPhoto` | Live video stays on your device; photos are used once to measure you and are never stored. | لائیو ویڈیو آپ کے آلے پر ہی رہتی ہے؛ تصاویر صرف ایک بار پیمائش کے لیے استعمال ہوتی ہیں اور کبھی محفوظ نہیں کی جاتیں۔ | |
| 37 | `profileTitle` | A little about you | اپنے بارے میں تھوڑا بتائیں | |
| 38 | `profileIntro` | Used only to estimate your measurements and size. | صرف آپ کی پیمائش اور سائز کا اندازہ لگانے کے لیے۔ | |
| 39 | `units` | Units | اکائیاں | |
| 40 | `metric` | cm · kg | سینٹی میٹر · کلو | |
| 41 | `imperial` | ft-in · lb | فٹ انچ · پاؤنڈ | |
| 42 | `height` | Height | قد | |
| 43 | `weight` | Weight | وزن | |
| 44 | `cm` | cm | سینٹی میٹر | |
| 45 | `kg` | kg | کلو | |
| 46 | `ft` | ft | فٹ | |
| 47 | `inch` | in | انچ | |
| 48 | `lb` | lb | پاؤنڈ | |
| 49 | `heightCmAria` | Height in centimetres | قد سینٹی میٹر میں | |
| 50 | `heightFtAria` | Height feet | قد، فٹ | |
| 51 | `heightInAria` | Height inches | قد، انچ | |
| 52 | `weightKgAria` | Weight in kilograms | وزن کلوگرام میں | |
| 53 | `weightLbAria` | Weight in pounds | وزن پاؤنڈ میں | |
| 54 | `ageRange` | Age range | عمر کی حد | |
| 55 | `bodyType` | Body type | جسم کی قسم | |
| 56 | `genders.FEMALE` | Female | خاتون | |
| 57 | `genders.MALE` | Male | مرد | |
| 58 | `genders.PREFER_NOT_TO_SAY` | Prefer not to say | نہیں بتانا چاہتے | |
| 59 | `fitQuestion` | How do you like your clothes to fit? | آپ کو کپڑوں کی فٹنگ کیسی پسند ہے؟ | |
| 60 | `fits.SLIM` | Slim | تنگ | |
| 61 | `fits.REGULAR` | Regular | عام | |
| 62 | `fits.LOOSE` | Loose | ڈھیلی | |
| 63 | `findSize` | Find my size | میرا سائز معلوم کریں | |
| 64 | `profileNote` | Stored only for this session. Nothing is linked to your name. | صرف اسی سیشن کے لیے محفوظ۔ کچھ بھی آپ کے نام سے منسلک نہیں۔ | |
| 65 | `chooseAge` | Choose your age range. | اپنی عمر کی حد منتخب کریں۔ | |
| 66 | `chooseBody` | Choose a body type. | جسم کی قسم منتخب کریں۔ | |
| 67 | `heightMissing` | Enter your height. | اپنا قد درج کریں۔ | |
| 68 | `heightRange` | Height must be between 120 and 220 cm. | قد 120 سے 220 سینٹی میٹر کے درمیان ہونا چاہیے۔ | |
| 69 | `weightMissing` | Enter your weight. | اپنا وزن درج کریں۔ | |
| 70 | `weightRange` | Weight must be between 35 and 200 kg (78–440 lb). | وزن 35 سے 200 کلو (78 سے 440 پاؤنڈ) کے درمیان ہونا چاہیے۔ | |
| 71 | `fitLabels.SLIM` | Slim fit | تنگ فٹنگ | |
| 72 | `fitLabels.REGULAR` | Regular fit | عام فٹنگ | |
| 73 | `fitLabels.LOOSE` | Loose fit | ڈھیلی فٹنگ | |
| 74 | `profileWords` | your height, weight, age range and body type | آپ کے قد، وزن، عمر کی حد اور جسم کی قسم | |
| 75 | `accuracy` | Accurate to about ±{1} cm. | درستی تقریباً ±{1} سینٹی میٹر۔ | |
| 76 | `measuredFrom (yes)` | Measured from your front and side photos and {1}. | آپ کی سامنے اور سائیڈ کی تصاویر اور {1} سے ناپا گیا۔ | |
| 77 | `measuredFrom (no)` | Measured from your photo and {1}. | آپ کی تصویر اور {1} سے ناپا گیا۔ | |
| 78 | `couldNotMeasure (yes)` | We couldn’t measure your photos: {1} Estimated from {2} instead. | ہم آپ کی تصاویر سے پیمائش نہیں کر سکے: {1} اس کے بجائے {2} سے اندازہ لگایا گیا۔ | |
| 79 | `couldNotMeasure (no)` | We couldn’t measure your photo: {1} Estimated from {2} instead. | ہم آپ کی تصویر سے پیمائش نہیں کر سکے: {1} اس کے بجائے {2} سے اندازہ لگایا گیا۔ | |
| 80 | `estimatedFrom` | Estimated from {1}. | {1} سے اندازہ لگایا گیا۔ | |
| 81 | `noSize` | We couldn’t get your size | ہم آپ کا سائز معلوم نہیں کر سکے | |
| 82 | `tryAgain` | Try again | دوبارہ کوشش کریں | |
| 83 | `measuringPhoto` | Measuring your photo… | آپ کی تصویر سے پیمائش ہو رہی ہے… | |
| 84 | `findingSize` | Finding your size… | آپ کا سائز معلوم کیا جا رہا ہے… | |
| 85 | `measuringText` | Measuring your body from the photo, then comparing it with this brand’s size chart. The photo is used once and never stored. | تصویر سے آپ کے جسم کی پیمائش کر کے اسے اس برانڈ کے سائز چارٹ سے ملایا جا رہا ہے۔ تصویر صرف ایک بار استعمال ہوتی ہے اور محفوظ نہیں کی جاتی۔ | |
| 86 | `findingText` | Estimating your measurements and comparing them with this brand’s size chart. | آپ کی پیمائش کا اندازہ لگا کر اسے اس برانڈ کے سائز چارٹ سے ملایا جا رہا ہے۔ | |
| 87 | `yourFit` | Here’s your fit | یہ رہا آپ کا سائز | |
| 88 | `recommendedAria` | Recommended size {1} | تجویز کردہ سائز {1} | |
| 89 | `recommended` | Recommended size | تجویز کردہ سائز | |
| 90 | `levels.High` | High | زیادہ | |
| 91 | `levels.Medium` | Medium | درمیانہ | |
| 92 | `levels.Low` | Low | کم | |
| 93 | `confidence` | {1} confidence · {2}% | اعتماد {1} · {2}% | |
| 94 | `yourMeasurements` | Your measurements | آپ کی پیمائش | |
| 95 | `yourEstimated` | Your estimated measurements | آپ کی اندازاً پیمائش | |
| 96 | `dims.chest` | Chest | سینہ | |
| 97 | `dims.waist` | Waist | کمر | |
| 98 | `dims.hip` | Hip | کولہے | |
| 99 | `dims.shoulder` | Shoulder | کندھے | |
| 100 | `backWithSize` | Back to the product · size {1} | پروڈکٹ پر واپس جائیں · سائز {1} | |
| 101 | `startOver` | Start over | دوبارہ شروع کریں | |
| 102 | `addPhoto` | Add a photo for a closer fit | زیادہ درست سائز کے لیے تصویر شامل کریں | |
| 103 | `addPhotoTitle` | Add a photo | تصویر شامل کریں | |
| 104 | `addPhotoText` | A photo lets SmartFit measure you instead of estimating, so the size is usually closer. Your fit profile is kept, so you won’t type it again. | تصویر سے SmartFit اندازہ لگانے کے بجائے آپ کی پیمائش کرتا ہے، اس لیے سائز عموماً زیادہ درست ہوتا ہے۔ آپ کی معلومات محفوظ ہیں، دوبارہ لکھنے کی ضرورت نہیں۔ | |
| 105 | `agreePhotos` | I agree to temporary processing of my photos. | مجھے اپنی تصاویر کی عارضی پروسیسنگ منظور ہے۔ | |
| 106 | `backToResult` | Back to my size | اپنے سائز پر واپس جائیں | |
| 107 | `camInsecure` | The camera only works on secure (https) pages. You can upload a photo instead. | کیمرہ صرف محفوظ (https) صفحات پر کام کرتا ہے۔ آپ اس کے بجائے تصویر اپ لوڈ کر سکتے ہیں۔ | |
| 108 | `camBlocked` | Camera access was blocked. To use it, allow the camera for this site in your browser’s settings (the camera or lock icon next to the address), then try again — or upload a photo instead. | کیمرے کی اجازت بند ہے۔ اسے استعمال کرنے کے لیے براؤزر کی سیٹنگز میں اس سائٹ کو کیمرے کی اجازت دیں (ایڈریس کے ساتھ کیمرے یا تالے کا نشان)، پھر دوبارہ کوشش کریں — یا اس کے بجائے تصویر اپ لوڈ کریں۔ | |
| 109 | `camNotFound` | We couldn’t find a camera on this device. You can upload a photo instead. | اس آلے پر کوئی کیمرہ نہیں ملا۔ آپ اس کے بجائے تصویر اپ لوڈ کر سکتے ہیں۔ | |
| 110 | `camBusy` | Your camera couldn’t start. It may be in use by another app or browser tab (for example Zoom, Teams or the Camera app) — close it and try again, or upload a photo instead. | آپ کا کیمرہ شروع نہیں ہو سکا۔ شاید کوئی دوسری ایپ یا براؤزر ٹیب اسے استعمال کر رہا ہے (مثلاً Zoom، Teams یا Camera ایپ) — اسے بند کر کے دوبارہ کوشش کریں، یا تصویر اپ لوڈ کریں۔ | |
| 111 | `camFailed` | We couldn’t start the camera. You can try again or upload a photo instead. | ہم کیمرہ شروع نہیں کر سکے۔ آپ دوبارہ کوشش کر سکتے ہیں یا اس کے بجائے تصویر اپ لوڈ کر سکتے ہیں۔ | |
| 112 | `notImage` | Please choose a photo (JPEG, PNG or HEIC). | براہِ کرم ایک تصویر منتخب کریں (JPEG، PNG یا HEIC)۔ | |
| 113 | `tooLarge` | That photo is larger than {1} MB. Please choose a smaller one. | یہ تصویر {1} MB سے بڑی ہے۔ براہِ کرم چھوٹی تصویر منتخب کریں۔ | |
| 114 | `cantUse` | We can’t use this photo. {1} | ہم یہ تصویر استعمال نہیں کر سکتے۔ {1} | |
| 115 | `cantOpen` | We couldn’t open that photo. Please try a JPEG or PNG. | ہم یہ تصویر نہیں کھول سکے۔ براہِ کرم JPEG یا PNG تصویر آزمائیں۔ | |
| 116 | `loadingGuidance` | Loading pose guidance… | پوز کی رہنمائی لوڈ ہو رہی ہے… | |
| 117 | `guidanceFailed` | Pose guidance couldn’t load on this device. You can still upload a photo, but we can’t check it first. | اس آلے پر پوز کی رہنمائی لوڈ نہیں ہو سکی۔ آپ پھر بھی تصویر اپ لوڈ کر سکتے ہیں، لیکن ہم اسے پہلے جانچ نہیں سکیں گے۔ | |
| 118 | `cameraScan` | Camera scan | کیمرہ اسکین | |
| 119 | `stopCamera` | Stop camera | کیمرہ بند کریں | |
| 120 | `liveView (yes)` | Front view · Live | سامنے کا رخ · لائیو | |
| 121 | `liveView (no)` | Side view · Live | سائیڈ کا رخ · لائیو | |
| 122 | `switchCamera` | Switch camera | کیمرہ تبدیل کریں | |
| 123 | `guidanceUnavailable` | Pose guidance unavailable — use Upload | پوز کی رہنمائی دستیاب نہیں — اپ لوڈ استعمال کریں | |
| 124 | `gettingReady` | Getting ready… | تیاری ہو رہی ہے… | |
| 125 | `onePerson` | One person | ایک فرد | |
| 126 | `fullBody` | Full body | پورا جسم | |
| 127 | `goodLight` | Good light | اچھی روشنی | |
| 128 | `upload` | Upload | اپ لوڈ | |
| 129 | `takePhoto` | Take photo | تصویر لیں | |
| 130 | `view` | View | رخ | |
| 131 | `front` | Front | سامنے | |
| 132 | `side` | Side | سائیڈ | |
| 133 | `sideOptional` | Side optional | سائیڈ اختیاری | |
| 134 | `lockNote` | On-device pose guidance · video never leaves your device | پوز کی رہنمائی آلے پر ہی · ویڈیو آپ کے آلے سے باہر نہیں جاتی | |
| 135 | `photoTitle (yes)` | Your front photo | آپ کی سامنے کی تصویر | |
| 136 | `photoTitle (no)` | Your side photo | آپ کی سائیڈ کی تصویر | |
| 137 | `photoAlt (yes)` | Captured front photo | لی گئی سامنے کی تصویر | |
| 138 | `photoAlt (no)` | Captured side photo | لی گئی سائیڈ کی تصویر | |
| 139 | `sentOnce` | This photo is sent once to measure you and is never stored. | یہ تصویر صرف ایک بار پیمائش کے لیے بھیجی جاتی ہے اور کبھی محفوظ نہیں کی جاتی۔ | |
| 140 | `usePhoto` | Use this photo | یہ تصویر استعمال کریں | |
| 141 | `retake` | Retake | دوبارہ لیں | |
| 142 | `frontReady` | Front photo ready | سامنے کی تصویر تیار ہے | |
| 143 | `sideHelps` | A side photo can help us measure your depth more accurately. It’s optional. | سائیڈ کی تصویر سے ہم آپ کے جسم کی گہرائی زیادہ درست ناپ سکتے ہیں۔ یہ اختیاری ہے۔ | |
| 144 | `addSide` | Add a side photo | سائیڈ کی تصویر شامل کریں | |
| 145 | `tips[1]` | Stand 2–3 m back so your whole body fits, head to feet. | 2 سے 3 میٹر پیچھے کھڑے ہوں تاکہ سر سے پاؤں تک پورا جسم فریم میں آئے۔ | |
| 146 | `tips[2]` | Wear fitted clothes and hold your arms slightly away from your body. | فٹ کپڑے پہنیں اور بازو جسم سے تھوڑا دور رکھیں۔ | |
| 147 | `tips[3]` | Use good, even light — not in front of a bright window. | اچھی اور یکساں روشنی میں کھڑے ہوں — تیز روشنی والی کھڑکی کے سامنے نہیں۔ | |
| 148 | `tips[4]` | Only you in the frame. | فریم میں صرف آپ ہوں۔ | |
| 149 | `cameraUnavailable` | Camera unavailable | کیمرہ دستیاب نہیں | |
| 150 | `uploadInstead` | Upload a photo instead | اس کے بجائے تصویر اپ لوڈ کریں | |
| 151 | `tryCameraAgain` | Try the camera again | کیمرہ دوبارہ آزمائیں | |
| 152 | `scanTitle (yes)` | Let’s scan you | آئیے آپ کو اسکین کریں | |
| 153 | `scanTitle (no)` | Now a side photo | اب سائیڈ کی تصویر | |
| 154 | `scanIntro` | Prop your phone or laptop up, step back and we’ll guide you. The photo is taken automatically after a 3-second countdown. | اپنا فون یا لیپ ٹاپ کسی چیز کے سہارے کھڑا کریں، پیچھے ہٹیں اور ہم آپ کی رہنمائی کریں گے۔ 3 سیکنڈ کی الٹی گنتی کے بعد تصویر خود بخود لی جاتی ہے۔ | |
| 155 | `startCamera` | Start camera | کیمرہ شروع کریں | |
| 156 | `uploadTitle (yes)` | Upload a full-body photo | سر سے پاؤں تک کی تصویر اپ لوڈ کریں | |
| 157 | `uploadTitle (no)` | Upload a side photo | سائیڈ کی تصویر اپ لوڈ کریں | |
| 158 | `uploadIntro (yes)` | A recent photo, facing the camera, head to feet. | حالیہ تصویر، کیمرے کی طرف رخ کر کے، سر سے پاؤں تک۔ | |
| 159 | `uploadIntro (no)` | Standing sideways, head to feet. | سائیڈ پر کھڑے ہو کر، سر سے پاؤں تک۔ | |
| 160 | `checkingPhoto` | Checking your photo… | آپ کی تصویر جانچی جا رہی ہے… | |
| 161 | `choosePhoto` | Choose a photo | تصویر منتخب کریں | |
| 162 | `useCamera` | Use the camera instead | اس کے بجائے کیمرہ استعمال کریں | |
| 163 | `withoutSide` | Continue without a side photo | سائیڈ کی تصویر کے بغیر جاری رکھیں | |
| 164 | `skipPhoto` | Skip — size me without a photo | چھوڑیں — بغیر تصویر میرا سائز بتائیں | |
| 165 | `photoPrivacy` | Live video stays on your device. Photos are used once to measure you and are never stored. | لائیو ویڈیو آپ کے آلے پر ہی رہتی ہے۔ تصاویر صرف ایک بار پیمائش کے لیے استعمال ہوتی ہیں اور کبھی محفوظ نہیں کی جاتیں۔ | |
| 166 | `live.none` | Step into the frame so we can see you | فریم میں آئیں تاکہ ہم آپ کو دیکھ سکیں | |
| 167 | `live.many` | Only one person in the frame, please | براہِ کرم فریم میں صرف ایک فرد ہو | |
| 168 | `live.dark` | Too dark — turn on a light or face a window | بہت اندھیرا ہے — روشنی جلائیں یا کھڑکی کی طرف رخ کریں | |
| 169 | `live.bright` | Too bright — move away from direct light | روشنی بہت تیز ہے — براہِ راست روشنی سے ہٹ جائیں | |
| 170 | `live.backlit` | There’s bright light behind you — face the window or lamp instead | آپ کے پیچھے تیز روشنی ہے — کھڑکی یا لیمپ کی طرف رخ کریں | |
| 171 | `live.head` | Step back so your whole head is in view | پیچھے ہٹیں تاکہ آپ کا پورا سر نظر آئے | |
| 172 | `live.feet` | Step back so your feet are in view | پیچھے ہٹیں تاکہ آپ کے پاؤں نظر آئیں | |
| 173 | `live.small` | Come a little closer | تھوڑا قریب آئیں | |
| 174 | `live.back` | Step back a little | تھوڑا پیچھے ہٹیں | |
| 175 | `live.centre` | Move to the centre of the frame | فریم کے بیچ میں آئیں | |
| 176 | `live.front` | Face the camera with your arms slightly away from your body | کیمرے کی طرف رخ کریں اور بازو جسم سے تھوڑا دور رکھیں | |
| 177 | `live.side` | Turn sideways to the camera | کیمرے کی طرف سائیڈ سے کھڑے ہوں | |
| 178 | `live.still` | Hold still | بغیر ہلے کھڑے رہیں | |
| 179 | `live.ok` | Perfect — hold still | بہترین — بغیر ہلے کھڑے رہیں | |
| 180 | `photo.none` | We couldn’t find a person in it. | اس میں کوئی فرد نظر نہیں آیا۔ | |
| 181 | `photo.many` | Only one person should be in the photo. | تصویر میں صرف ایک فرد ہونا چاہیے۔ | |
| 182 | `photo.dark` | You look too dark in it. Choose a photo taken in better light. | اس میں آپ بہت اندھیرے میں ہیں۔ بہتر روشنی میں لی گئی تصویر منتخب کریں۔ | |
| 183 | `photo.bright` | You look washed out by bright light in it. Choose a photo with softer light. | اس میں تیز روشنی کی وجہ سے آپ واضح نظر نہیں آ رہے۔ ہلکی روشنی والی تصویر منتخب کریں۔ | |
| 184 | `photo.backlit` | There’s strong light behind you, so you look too dark. Choose a photo where the light is on you. | آپ کے پیچھے تیز روشنی ہے، اس لیے آپ اندھیرے میں ہیں۔ ایسی تصویر منتخب کریں جس میں روشنی آپ پر ہو۔ | |
| 185 | `photo.head` | Your head is cut off. Choose a photo that shows you from head to feet. | آپ کا سر کٹا ہوا ہے۔ سر سے پاؤں تک کی تصویر منتخب کریں۔ | |
| 186 | `photo.feet` | Your feet aren’t in it. Choose a photo that shows you from head to feet. | اس میں آپ کے پاؤں نظر نہیں آ رہے۔ سر سے پاؤں تک کی تصویر منتخب کریں۔ | |
| 187 | `photo.small` | You’re very small in it. Choose a closer photo, or crop it around you. | اس میں آپ بہت چھوٹے نظر آ رہے ہیں۔ قریب سے لی گئی تصویر منتخب کریں یا اسے اپنے گرد کراپ کریں۔ | |
| 188 | `photo.back` | Choose a photo that shows you from head to feet. | سر سے پاؤں تک کی تصویر منتخب کریں۔ | |
| 189 | `photo.centre` | Choose a photo that shows you from head to feet. | سر سے پاؤں تک کی تصویر منتخب کریں۔ | |
| 190 | `photo.front` | Choose a photo where you face the camera, arms slightly away from your body. | ایسی تصویر منتخب کریں جس میں آپ کیمرے کی طرف رخ کیے ہوں اور بازو جسم سے تھوڑا دور ہوں۔ | |
| 191 | `photo.side` | Choose a photo where you stand sideways to the camera. | ایسی تصویر منتخب کریں جس میں آپ کیمرے کی طرف سائیڈ سے کھڑے ہوں۔ | |
| 192 | `photo.still` |  |  | |
| 193 | `photo.ok` |  |  | |

## 2. Sentences the server writes (40 rows)

These are size reasons, photo notes and error messages. The server builds them in both languages, so the shopper can switch language on the result screen without measuring again.

| # | Where | English | Urdu (draft) | OK / correction |
|---|---|---|---|---|
| 1 | reason: below_chart (chest) | Your estimated chest ({value} cm) is below this brand’s smallest size, {size} ({lo}–{hi} cm), so {size} is the closest it offers. | سینے کی اندازاً پیمائش ({value} سینٹی میٹر) اس برانڈ کے سب سے چھوٹے سائز {size} ({lo}–{hi} سینٹی میٹر) سے کم ہے، اس لیے {size} ہی سب سے قریبی سائز ہے۔ | |
| 2 | reason: above_chart (chest) | Your estimated chest ({value} cm) is above this brand’s largest size, {size} ({lo}–{hi} cm), so {size} is the closest it offers. | سینے کی اندازاً پیمائش ({value} سینٹی میٹر) اس برانڈ کے سب سے بڑے سائز {size} ({lo}–{hi} سینٹی میٹر) سے زیادہ ہے، اس لیے {size} ہی سب سے قریبی سائز ہے۔ | |
| 3 | reason: inside (chest) | Your chest ({value} cm) sits inside this brand’s {size} range ({lo}–{hi} cm). | سینے کی پیمائش ({value} سینٹی میٹر) اس برانڈ کے سائز {size} کی حد ({lo}–{hi} سینٹی میٹر) کے اندر ہے۔ | |
| 4 | reason: just_below (chest) | Your chest ({value} cm) is just below this brand’s {size} range ({lo}–{hi} cm). | سینے کی پیمائش ({value} سینٹی میٹر) اس برانڈ کے سائز {size} کی حد ({lo}–{hi} سینٹی میٹر) سے تھوڑی کم ہے۔ | |
| 5 | reason: just_above (chest) | Your chest ({value} cm) is just above this brand’s {size} range ({lo}–{hi} cm). | سینے کی پیمائش ({value} سینٹی میٹر) اس برانڈ کے سائز {size} کی حد ({lo}–{hi} سینٹی میٹر) سے تھوڑی زیادہ ہے۔ | |
| 6 | measurement name: chest | chest | سینے | |
| 7 | measurement name: hip | hip | کولہوں | |
| 8 | measurement name: shoulder | shoulder | کندھوں | |
| 9 | measurement name: waist | waist | کمر | |
| 10 | reason: other measurement (snug) | Your hip ({value} cm) is outside {size}’s range ({lo}–{hi} cm), so it may feel snug there. | کولہوں کی پیمائش ({value} سینٹی میٹر) سائز {size} کی حد ({lo}–{hi} سینٹی میٹر) سے باہر ہے، اس لیے یہ وہاں تنگ محسوس ہو سکتا ہے۔ | |
| 11 | reason: other measurement (loose) | Your hip ({value} cm) is outside {size}’s range ({lo}–{hi} cm), so it may feel loose there. | کولہوں کی پیمائش ({value} سینٹی میٹر) سائز {size} کی حد ({lo}–{hi} سینٹی میٹر) سے باہر ہے، اس لیے یہ وہاں ڈھیلا محسوس ہو سکتا ہے۔ | |
| 12 | reason: fit (slim) | We allowed for your slim fit preference. | ہم نے آپ کی پسندیدہ تنگ فٹنگ کا خیال رکھا ہے۔ | |
| 13 | reason: fit (loose) | We allowed for your loose fit preference. | ہم نے آپ کی پسندیدہ ڈھیلی فٹنگ کا خیال رکھا ہے۔ | |
| 14 | alternative (bigger) | You’re close to {size} too — choose it for a roomier fit. | آپ {size} کے بھی قریب ہیں — کھلی فٹنگ کے لیے اسے منتخب کریں۔ | |
| 15 | alternative (smaller) | You’re close to {size} too — choose it for a closer fit. | آپ {size} کے بھی قریب ہیں — جسم کے ساتھ زیادہ فٹ رہنے کے لیے اسے منتخب کریں۔ | |
| 16 | no size chart | This store hasn’t added a size chart yet, so we can’t suggest a size. Here are your estimated measurements to compare with the store’s size guide. | اس اسٹور نے ابھی سائز چارٹ شامل نہیں کیا، اس لیے ہم سائز تجویز نہیں کر سکتے۔ اسٹور کی سائز گائیڈ سے موازنے کے لیے یہ رہی آپ کی اندازاً پیمائش۔ | |
| 17 | photo note: unreadable | We couldn’t open that photo. | ہم یہ تصویر نہیں کھول سکے۔ | |
| 18 | photo note: no_person | We couldn’t find a person in the photo. | تصویر میں کوئی فرد نظر نہیں آیا۔ | |
| 19 | photo note: many_people | There is more than one person in the photo. | تصویر میں ایک سے زیادہ افراد ہیں۔ | |
| 20 | photo note: too_small | You’re too small in the photo to measure. | تصویر میں آپ پیمائش کے لیے بہت چھوٹے نظر آ رہے ہیں۔ | |
| 21 | photo note: not_front | In the front photo you need to face the camera. | سامنے کی تصویر میں آپ کا رخ کیمرے کی طرف ہونا چاہیے۔ | |
| 22 | photo note: not_side | In the side photo you need to stand sideways to the camera. | سائیڈ کی تصویر میں آپ کو کیمرے کی طرف سائیڈ سے کھڑا ہونا چاہیے۔ | |
| 23 | photo note: outline | We couldn’t see your outline clearly. Try a plainer background. | ہم آپ کا خاکہ واضح طور پر نہیں دیکھ سکے۔ سادہ پس منظر آزمائیں۔ | |
| 24 | photo note: not_full_body | We need your whole body in the photo, head to feet. | تصویر میں سر سے پاؤں تک آپ کا پورا جسم ہونا چاہیے۔ | |
| 25 | photo note: feet | We couldn’t see where your feet end. Stand on a plain floor, away from objects. | ہم نہیں دیکھ سکے کہ آپ کے پاؤں کہاں ختم ہوتے ہیں۔ سادہ فرش پر، چیزوں سے دور کھڑے ہوں۔ | |
| 26 | photo note: measure | We couldn’t measure your outline. Wear fitted clothes and hold your arms slightly away from your body. | ہم آپ کا خاکہ ناپ نہیں سکے۔ فٹ کپڑے پہنیں اور بازو جسم سے تھوڑا دور رکھیں۔ | |
| 27 | photo note: side photo not used (prefix) | We used only your front photo: … | ہم نے صرف آپ کی سامنے کی تصویر استعمال کی: … | |
| 28 | photo note: disagree | Your photo and your height and weight gave very different results, often because of loose clothing, … | آپ کی تصویر اور آپ کے قد اور وزن سے بہت مختلف نتائج آئے، عموماً ڈھیلے کپڑوں کی وجہ سے، اس لیے ہم نے آپ کا قد اور وزن استعمال کیا۔ | |
| 29 | error | Publishable key missing. | SmartFit اس اسٹور پر ابھی دستیاب نہیں۔ | |
| 30 | error | Invalid or revoked publishable key. | SmartFit اس اسٹور پر ابھی دستیاب نہیں۔ | |
| 31 | error | Origin not allowed for this key. | SmartFit اس اسٹور پر ابھی دستیاب نہیں۔ | |
| 32 | error | Only adults (18+) can give consent. | صرف بالغ افراد (18+) رضامندی دے سکتے ہیں۔ | |
| 33 | error | Consent missing or expired. Please restart from the 18+ check. | آپ کی رضامندی کی مدت ختم ہو گئی ہے۔ براہِ کرم 18+ کی تصدیق سے دوبارہ شروع کریں۔ | |
| 34 | error | A profile was already saved for this consent. | اس رضامندی کے لیے معلومات پہلے ہی محفوظ ہو چکی ہیں۔ | |
| 35 | error | Session missing or expired. Please restart from the 18+ check. | آپ کا سیشن ختم ہو گیا ہے۔ براہِ کرم 18+ کی تصدیق سے دوبارہ شروع کریں۔ | |
| 36 | error | Size chart not found for this store. | اس اسٹور کا یہ سائز چارٹ نہیں ملا۔ | |
| 37 | error | Sizing is busy right now. Please try again in a moment. | اس وقت سائزنگ مصروف ہے۔ براہِ کرم تھوڑی دیر میں دوبارہ کوشش کریں۔ | |
| 38 | error | Please send a JPEG, PNG or WebP photo. | براہِ کرم JPEG، PNG یا WebP تصویر بھیجیں۔ | |
| 39 | error | Photo is larger than 5 MB. | تصویر 5 MB سے بڑی ہے۔ | |
| 40 | too many tries | Too many tries in a short time. Please wait about 12 seconds and try again. | مختصر وقت میں بہت زیادہ کوششیں ہو گئیں۔ براہِ کرم تقریباً 12 سیکنڈ انتظار کر کے دوبارہ کوشش کریں۔ | |
