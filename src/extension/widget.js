// The one chat box, used by the web page and the extension.
// Python returns results in score order. Older servers provide only checked and directory.
const LINK_STATUS = {
  en: ['Checked', 'Not checked'], hi: ['जाँचा गया', 'जाँचा नहीं गया'],
  mr: ['तपासलेले', 'तपासलेले नाही'], gu: ['ચકાસેલ', 'ચકાસેલ નથી'],
  ta: ['சரிபார்க்கப்பட்டது', 'சரிபார்க்கப்படவில்லை'], te: ['తనిఖీ చేయబడింది', 'తనిఖీ చేయలేదు'],
  kn: ['ಪರಿಶೀಲಿಸಲಾಗಿದೆ', 'ಪರಿಶೀಲಿಸಿಲ್ಲ'], ml: ['പരിശോധിച്ചു', 'പരിശോധിച്ചിട്ടില്ല'],
  bn: ['যাচাই করা হয়েছে', 'যাচাই করা হয়নি'], pa: ['ਜਾਂਚਿਆ ਗਿਆ', 'ਜਾਂਚਿਆ ਨਹੀਂ ਗਿਆ'],
};

// All screen text is written in advance. No translation model runs.
const TEXT = {
  en: { name: 'English', title: 'Government services', ph: 'What do you need?', go: 'Search', wait: 'Searching…', checked: 'Checked links', none: 'No good match. Try other words.', off: 'Cannot reach the server. Is it running?', open: 'Open page', path: 'On that site:', ask: 'Ask', eg: ['Pay water bill', 'New voter card', 'Income certificate'] },
  hi: { name: 'हिन्दी', title: 'सरकारी सेवाएँ', ph: 'आपको क्या चाहिए?', go: 'खोजें', wait: 'खोज रहे हैं…', checked: 'जाँचे हुए लिंक', none: 'कुछ नहीं मिला। दूसरे शब्दों में पूछें।', off: 'सर्वर से संपर्क नहीं हो पाया।', open: 'पेज खोलें', path: 'वेबसाइट पर:', ask: 'पूछें', eg: ['पानी का बिल भरना है', 'नया वोटर कार्ड', 'आय प्रमाण पत्र'] },
  mr: { name: 'मराठी', title: 'सरकारी सेवा', ph: 'तुम्हाला काय हवे आहे?', go: 'शोधा', wait: 'शोधत आहे…', checked: 'तपासलेले दुवे', none: 'काही सापडले नाही. वेगळ्या शब्दांत विचारा.', off: 'सर्व्हरशी संपर्क होत नाही.', open: 'पान उघडा', path: 'त्या वेबसाइटवर:', ask: 'विचारा', eg: ['पाण्याचे बिल भरायचे', 'नवीन मतदान कार्ड', 'उत्पन्नाचा दाखला'] },
  gu: { name: 'ગુજરાતી', title: 'સરકારી સેવાઓ', ph: 'તમારે શું જોઈએ છે?', go: 'શોધો', wait: 'શોધી રહ્યા છીએ…', checked: 'ચકાસેલી લિંક', none: 'કંઈ મળ્યું નહીં. બીજા શબ્દોમાં પૂછો.', off: 'સર્વર સાથે સંપર્ક થતો નથી.', open: 'પેજ ખોલો', path: 'વેબસાઇટ પર:', ask: 'પૂછો', eg: ['પાણીનું બિલ ભરવું છે', 'નવું ચૂંટણી કાર્ડ', 'આવકનો દાખલો'] },
  ta: { name: 'தமிழ்', title: 'அரசுச் சேவைகள்', ph: 'உங்களுக்கு என்ன வேண்டும்?', go: 'தேடு', wait: 'தேடுகிறது…', checked: 'சரிபார்க்கப்பட்ட இணைப்புகள்', none: 'பொருத்தம் இல்லை. வேறு சொற்களில் கேளுங்கள்.', off: 'சேவையகத்தை அடைய முடியவில்லை.', open: 'பக்கத்தைத் திற', path: 'அந்தத் தளத்தில்:', ask: 'கேளுங்கள்', eg: ['தண்ணீர் கட்டணம் செலுத்த', 'புதிய வாக்காளர் அட்டை', 'வருமானச் சான்றிதழ்'] },
  te: { name: 'తెలుగు', title: 'ప్రభుత్వ సేవలు', ph: 'మీకు ఏమి కావాలి?', go: 'వెతకండి', wait: 'వెతుకుతోంది…', checked: 'తనిఖీ చేసిన లింకులు', none: 'ఏమీ దొరకలేదు. వేరే మాటల్లో అడగండి.', off: 'సర్వర్ అందుబాటులో లేదు.', open: 'పేజీ తెరవండి', path: 'ఆ సైట్‌లో:', ask: 'అడగండి', eg: ['నీటి బిల్లు కట్టాలి', 'కొత్త ఓటరు కార్డు', 'ఆదాయ ధృవీకరణ పత్రం'] },
  kn: { name: 'ಕನ್ನಡ', title: 'ಸರ್ಕಾರಿ ಸೇವೆಗಳು', ph: 'ನಿಮಗೆ ಏನು ಬೇಕು?', go: 'ಹುಡುಕಿ', wait: 'ಹುಡುಕಲಾಗುತ್ತಿದೆ…', checked: 'ಪರಿಶೀಲಿಸಿದ ಲಿಂಕ್‌ಗಳು', none: 'ಏನೂ ಸಿಗಲಿಲ್ಲ. ಬೇರೆ ಪದಗಳಲ್ಲಿ ಕೇಳಿ.', off: 'ಸರ್ವರ್ ತಲುಪಲಾಗುತ್ತಿಲ್ಲ.', open: 'ಪುಟ ತೆರೆಯಿರಿ', path: 'ಆ ಸೈಟ್‌ನಲ್ಲಿ:', ask: 'ಕೇಳಿ', eg: ['ನೀರಿನ ಬಿಲ್ ಕಟ್ಟಬೇಕು', 'ಹೊಸ ಮತದಾರರ ಚೀಟಿ', 'ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ'] },
  ml: { name: 'മലയാളം', title: 'സർക്കാർ സേവനങ്ങൾ', ph: 'നിങ്ങൾക്ക് എന്താണ് വേണ്ടത്?', go: 'തിരയുക', wait: 'തിരയുന്നു…', checked: 'പരിശോധിച്ച ലിങ്കുകൾ', none: 'ഒന്നും കണ്ടെത്തിയില്ല. മറ്റു വാക്കുകളിൽ ചോദിക്കൂ.', off: 'സെർവറിൽ എത്താനാകുന്നില്ല.', open: 'പേജ് തുറക്കുക', path: 'ആ സൈറ്റിൽ:', ask: 'ചോദിക്കൂ', eg: ['വാട്ടർ ബിൽ അടയ്ക്കണം', 'പുതിയ വോട്ടർ കാർഡ്', 'വരുമാന സർട്ടിഫിക്കറ്റ്'] },
  bn: { name: 'বাংলা', title: 'সরকারি পরিষেবা', ph: 'আপনার কী দরকার?', go: 'খুঁজুন', wait: 'খোঁজা হচ্ছে…', checked: 'যাচাই করা লিঙ্ক', none: 'কিছু পাওয়া যায়নি। অন্যভাবে জিজ্ঞাসা করুন।', off: 'সার্ভারে পৌঁছানো যাচ্ছে না।', open: 'পাতা খুলুন', path: 'ওই সাইটে:', ask: 'জিজ্ঞাসা', eg: ['জলের বিল দিতে চাই', 'নতুন ভোটার কার্ড', 'আয়ের শংসাপত্র'] },
  pa: { name: 'ਪੰਜਾਬੀ', title: 'ਸਰਕਾਰੀ ਸੇਵਾਵਾਂ', ph: 'ਤੁਹਾਨੂੰ ਕੀ ਚਾਹੀਦਾ ਹੈ?', go: 'ਖੋਜੋ', wait: 'ਖੋਜ ਰਹੇ ਹਾਂ…', checked: 'ਜਾਂਚੇ ਹੋਏ ਲਿੰਕ', none: 'ਕੁਝ ਨਹੀਂ ਮਿਲਿਆ। ਹੋਰ ਸ਼ਬਦਾਂ ਵਿੱਚ ਪੁੱਛੋ।', off: 'ਸਰਵਰ ਨਾਲ ਸੰਪਰਕ ਨਹੀਂ ਹੋਇਆ।', open: 'ਪੰਨਾ ਖੋਲ੍ਹੋ', path: 'ਉਸ ਸਾਈਟ ਉੱਤੇ:', ask: 'ਪੁੱਛੋ', eg: ['ਪਾਣੀ ਦਾ ਬਿੱਲ ਭਰਨਾ ਹੈ', 'ਨਵਾਂ ਵੋਟਰ ਕਾਰਡ', 'ਆਮਦਨ ਸਰਟੀਫਿਕੇਟ'] },
};

// Location strings.
for (const [lang, values] of Object.entries({"en":["Use my location","All of India","Could not get your location. Pick your state."],"hi":["मेरी लोकेशन लें","पूरा भारत","लोकेशन नहीं मिली। अपना राज्य चुनें।"],"mr":["माझे ठिकाण वापरा","संपूर्ण भारत","ठिकाण मिळाले नाही. तुमचे राज्य निवडा."],"gu":["મારું સ્થાન વાપરો","આખું ભારત","સ્થાન મળ્યું નહીં. તમારું રાજ્ય પસંદ કરો."],"ta":["என் இருப்பிடம்","இந்தியா முழுவதும்","இருப்பிடம் கிடைக்கவில்லை. மாநிலத்தைத் தேர்வுசெய்க."],"te":["నా స్థానం వాడండి","భారతదేశం మొత్తం","స్థానం దొరకలేదు. మీ రాష్ట్రం ఎంచుకోండి."],"kn":["ನನ್ನ ಸ್ಥಳ ಬಳಸಿ","ಭಾರತ ಪೂರ್ತಿ","ಸ್ಥಳ ಸಿಗಲಿಲ್ಲ. ನಿಮ್ಮ ರಾಜ್ಯ ಆರಿಸಿ."],"ml":["എന്റെ സ്ഥലം","ഇന്ത്യ മുഴുവൻ","സ്ഥലം കിട്ടിയില്ല. സംസ്ഥാനം തിരഞ്ഞെടുക്കുക."],"bn":["আমার অবস্থান","সারা ভারত","অবস্থান পাওয়া যায়নি। রাজ্য বেছে নিন।"],"pa":["ਮੇਰੀ ਥਾਂ ਵਰਤੋ","ਪੂਰਾ ਭਾਰਤ","ਥਾਂ ਨਹੀਂ ਮਿਲੀ। ਆਪਣਾ ਰਾਜ ਚੁਣੋ।"]})) {
  ['useLoc', 'allIndia', 'locFail'].forEach((key, i) => { TEXT[lang][key] = values[i]; });
}

for (const [lang, [missing, pickPlace]] of Object.entries({"en":["This is not in our list for your state yet.","Each state has its own site. Choose your state above."],"hi":["आपके राज्य के लिए यह अभी हमारी सूची में नहीं है।","हर राज्य की अपनी वेबसाइट है। ऊपर अपना राज्य चुनें।"],"mr":["तुमच्या राज्यासाठी हे अजून आमच्या यादीत नाही.","प्रत्येक राज्याची वेगळी वेबसाइट आहे. वर तुमचे राज्य निवडा."],"gu":["તમારા રાજ્ય માટે આ હજી અમારી યાદીમાં નથી.","દરેક રાજ્યની અલગ વેબસાઇટ છે. ઉપર તમારું રાજ્ય પસંદ કરો."],"ta":["உங்கள் மாநிலத்திற்கு இது இன்னும் பட்டியலில் இல்லை.","ஒவ்வொரு மாநிலத்திற்கும் தனித் தளம். மேலே மாநிலத்தைத் தேர்வுசெய்க."],"te":["మీ రాష్ట్రానికి ఇది ఇంకా మా జాబితాలో లేదు.","ప్రతి రాష్ట్రానికి వేరే సైట్ ఉంది. పైన మీ రాష్ట్రం ఎంచుకోండి."],"kn":["ನಿಮ್ಮ ರಾಜ್ಯಕ್ಕೆ ಇದು ಇನ್ನೂ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ.","ಪ್ರತಿ ರಾಜ್ಯಕ್ಕೆ ಬೇರೆ ತಾಣವಿದೆ. ಮೇಲೆ ನಿಮ್ಮ ರಾಜ್ಯ ಆರಿಸಿ."],"ml":["നിങ്ങളുടെ സംസ്ഥാനത്തിന് ഇത് ഇതുവരെ പട്ടികയിലില്ല.","ഓരോ സംസ്ഥാനത്തിനും വേറെ സൈറ്റാണ്. മുകളിൽ സംസ്ഥാനം തിരഞ്ഞെടുക്കുക."],"bn":["আপনার রাজ্যের জন্য এটি এখনও তালিকায় নেই।","প্রতিটি রাজ্যের আলাদা সাইট। উপরে আপনার রাজ্য বেছে নিন।"],"pa":["ਤੁਹਾਡੇ ਰਾਜ ਲਈ ਇਹ ਅਜੇ ਸਾਡੀ ਸੂਚੀ ਵਿੱਚ ਨਹੀਂ।","ਹਰ ਰਾਜ ਦੀ ਆਪਣੀ ਸਾਈਟ ਹੈ। ਉੱਪਰ ਆਪਣਾ ਰਾਜ ਚੁਣੋ।"]})) Object.assign(TEXT[lang], { missing, pickPlace });

for (const [lang, text] of Object.entries({"en":"From the government directory (not checked, may open a home page)","hi":"सरकारी डायरेक्टरी से (जाँचे नहीं गए, होम पेज खुल सकता है)","mr":"सरकारी निर्देशिकेतून (तपासलेले नाहीत, मुख्य पान उघडू शकते)","gu":"સરકારી ડિરેક્ટરીમાંથી (ચકાસેલ નથી, હોમ પેજ ખૂલી શકે)","ta":"அரசுக் கோப்பகத்திலிருந்து (சரிபார்க்கப்படவில்லை, முகப்புப் பக்கம் திறக்கலாம்)","te":"ప్రభుత్వ డైరెక్టరీ నుండి (తనిఖీ చేయలేదు, హోమ్ పేజీ తెరవవచ్చు)","kn":"ಸರ್ಕಾರಿ ಡೈರೆಕ್ಟರಿಯಿಂದ (ಪರಿಶೀಲಿಸಿಲ್ಲ, ಮುಖಪುಟ ತೆರೆಯಬಹುದು)","ml":"സർക്കാർ ഡയറക്ടറിയിൽ നിന്ന് (പരിശോധിച്ചിട്ടില്ല, ഹോം പേജ് തുറന്നേക്കാം)","bn":"সরকারি ডিরেক্টরি থেকে (যাচাই করা নয়, হোম পেজ খুলতে পারে)","pa":"ਸਰਕਾਰੀ ਡਾਇਰੈਕਟਰੀ ਤੋਂ (ਜਾਂਚੇ ਨਹੀਂ ਗਏ, ਹੋਮ ਪੇਜ ਖੁੱਲ੍ਹ ਸਕਦਾ ਹੈ)"})) TEXT[lang].directory = text;

for (const [lang, text] of Object.entries({"en":"I live in a village (gram panchayat)","hi":"मैं गांव में रहता/रहती हूँ (ग्राम पंचायत)","mr":"मी गावात राहतो/राहते (ग्रामपंचायत)","gu":"હું ગામમાં રહું છું (ગ્રામ પંચાયત)","ta":"நான் கிராமத்தில் வசிக்கிறேன்","te":"నేను గ్రామంలో ఉంటాను","kn":"ನಾನು ಹಳ್ಳಿಯಲ್ಲಿ ವಾಸಿಸುತ್ತೇನೆ","ml":"ഞാൻ ഗ്രാമത്തിൽ താമസിക്കുന്നു","bn":"আমি গ্রামে থাকি","pa":"ਮੈਂ ਪਿੰਡ ਵਿੱਚ ਰਹਿੰਦਾ/ਰਹਿੰਦੀ ਹਾਂ"})) TEXT[lang].village = text;

const PLACES = { 'MH/Mumbai': 'Mumbai · मुंबई', 'MH/Pune': 'Pune · पुणे', MH: 'Maharashtra · महाराष्ट्र', UP: 'Uttar Pradesh · उत्तर प्रदेश', 'UP/Lucknow': 'Lucknow · लखनऊ', RJ: 'Rajasthan · राजस्थान', 'RJ/Jaipur': 'Jaipur · जयपुर', GJ: 'Gujarat · ગુજરાત', 'GJ/Ahmedabad': 'Ahmedabad · અમદાવાદ', KA: 'Karnataka · ಕರ್ನಾಟಕ', 'KA/Bengaluru': 'Bengaluru · ಬೆಂಗಳೂರು', TN: 'Tamil Nadu · தமிழ்நாடு', 'TN/Chennai': 'Chennai · சென்னை', DL: 'Delhi · दिल्ली', AP: 'Andhra Pradesh', AR: 'Arunachal Pradesh', AS: 'Assam', BR: 'Bihar', CG: 'Chhattisgarh', GA: 'Goa', HR: 'Haryana', HP: 'Himachal Pradesh', JH: 'Jharkhand', KL: 'Kerala', MP: 'Madhya Pradesh', MN: 'Manipur', ML: 'Meghalaya', MZ: 'Mizoram', NL: 'Nagaland', OD: 'Odisha', PB: 'Punjab', SK: 'Sikkim', TS: 'Telangana', TR: 'Tripura', UK: 'Uttarakhand', WB: 'West Bengal', AN: 'Andaman and Nicobar Islands', CH: 'Chandigarh', DN: 'Dadra and Nagar Haveli and Daman and Diu', JK: 'Jammu and Kashmir', LA: 'Ladakh', LD: 'Lakshadweep', PY: 'Puducherry' };

// State from coordinates, worked out on the device; the coordinates are never sent anywhere.
// ponytail: nearest city, wrong near borders; the user can correct it in the menu.
const CITIES = 'MH/Pune 18.52 73.86,MH 19.22 72.98,MH 19.03 73.03,MH 20.0 73.79,MH 21.15 79.09,MH 19.88 75.34,MH 16.7 74.24,MH 17.66 75.9,MH 20.93 77.75,MH 19.15 77.3,MH 21.0 75.56,MH 16.99 73.3,GJ/Ahmedabad 23.02 72.57,GJ 21.17 72.83,GJ 22.3 73.2,GJ 22.3 70.8,GJ 23.25 69.67,GJ 20.37 72.9,KA/Bengaluru 12.97 77.59,KA 12.3 76.64,KA 12.91 74.86,KA 15.36 75.12,KA 15.85 74.5,KA 17.33 76.83,TN/Chennai 13.08 80.27,TN 11.02 76.96,TN 9.93 78.12,TN 10.79 78.7,TN 8.71 77.76,TN 11.66 78.15,UP/Lucknow 26.85 80.95,UP 26.45 80.33,UP 25.32 82.97,UP 27.18 78.01,UP 28.98 77.71,UP 26.76 83.37,UP 25.44 81.85,UP 28.37 79.43,UP 28.54 77.39,UP 28.67 77.45,UP 25.45 78.57,RJ/Jaipur 26.91 75.79,RJ 26.24 73.02,RJ 24.59 73.71,RJ 28.02 73.31,RJ 25.21 75.86,RJ 26.45 74.64,DL 28.61 77.21,DL 28.74 77.07,DL 28.59 77.05,TS 17.39 78.49,TS 17.97 79.59,AP 16.51 80.65,AP 17.69 83.22,AP 13.63 79.42,KL 9.93 76.27,KL 8.52 76.94,KL 11.25 75.78,MP 23.26 77.41,MP 22.72 75.86,MP 23.18 79.95,MP 26.22 78.18,CG 21.25 81.63,GA 15.49 73.83,BR 25.59 85.14,BR 26.12 85.39,JH 23.34 85.31,WB 22.57 88.36,WB 26.73 88.4,OD 20.3 85.82,AS 26.14 91.74,CH 30.73 76.78,PB 31.63 74.87,PB 30.9 75.86,HR 28.46 77.03,HR 28.41 77.32,HR 29.15 75.72,UK 30.32 78.03,HP 31.1 77.17,JK 34.08 74.8,JK 32.73 74.86,LA 34.15 77.58,ML 25.58 91.89,MN 24.82 93.94,MZ 23.73 92.72,NL 25.67 94.11,TR 23.83 91.28,AR 27.08 93.62,SK 27.33 88.61,AN 11.62 92.73,PY 11.94 79.81,LD 10.57 72.64,DN 20.4 72.83'.split(',').map(c => c.split(' '));
function regionAt(lat, lon) {
  if (lat > 18.89 && lat < 19.27 && lon > 72.75 && lon < 72.965) return 'MH/Mumbai';
  const far = c => Math.hypot(c[1] - lat, (c[2] - lon) * Math.cos(lat * Math.PI / 180));
  const near = CITIES.reduce((a, b) => (far(b) < far(a) ? b : a));
  if (far(near) >= 4) return ''; // far from all of them: probably outside India
  return far(near) < 0.25 ? near[0] : near[0].split('/')[0]; // a city only when you are in it
}

// Which language was typed? Decided by script and a few common words (plain rules, no model).
function detectLang(q) {
  const scripts = { gu: /[઀-૿]/, ta: /[஀-௿]/, te: /[ఀ-౿]/, kn: /[ಀ-೿]/, ml: /[ഀ-ൿ]/, bn: /[ঀ-৿]/, pa: /[਀-੿]/ };
  for (const [lang, re] of Object.entries(scripts)) if (re.test(q)) return lang;
  if (/[ऀ-ॿ]/.test(q)) return /ळ|आहे|आहोत|कसे|कसा|कशी|मध्ये|पाहिजे|करायच|काढ|भरायच|नाही|आणि|माझ|तुम|चा( |$)|ची( |$)|चे( |$)/.test(q) ? 'mr' : 'hi';
  // Indian languages typed in English letters
  if (/\b(aahe|ahe|kasa|kase|kashi|pahije|karaycha|kadhaycha|bharaycha|madhe|majha|maza|dakhla|kuthe)\b/i.test(q)) return 'mr';
  if (/\b(hai|kaise|chahiye|karna|karein|kare|nikale|bharna|mera|meri|banwana|kahan)\b/i.test(q)) return 'hi';
  if (/\b(che|kevi|joiye|joie|karvu|bharvu|maru|mare|kyan)\b/i.test(q)) return 'gu';
  return 'en';
}

function mountWidget(root, ask, opts = {}) {
  const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
  let picked = opts.lang || 'auto', lang = picked === 'auto' ? 'en' : picked, last = null;

  const style = el('style', { textContent: `
    .w { --ink:#15181e; --board:#ffc914; --blue:#12429b; --line:#c9ccd1; --green:#17734a;
         font: 16px/1.45 "Noto Sans", "Nirmala UI", system-ui, sans-serif; color: var(--ink); text-align: left; }
    .w * { box-sizing: border-box; margin: 0; }
    .w button, .w select, .w input { font: inherit; color: var(--ink); }
    .w :focus-visible { outline: 3px solid var(--blue); outline-offset: 2px; }
    .w .bar { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; margin-bottom: 8px; }
    .w .bar .place { flex: 1; min-width: 0; }
    .w .bar button { padding: 6px 10px; border: 1px solid var(--line); border-radius: 6px; background: #fff; color: var(--blue); cursor: pointer; }
    .w .village { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 14px; cursor: pointer; }
    .w .village input { flex: none; width: 18px; height: 18px; padding: 0; }
    .w .note { font-size: 13px; color: #a3330b; margin-bottom: 6px; }
    .w .warn { margin-top: 16px; padding: 10px 12px; border-radius: 6px; background: #fff6d6; font-weight: 600; }
    .w select { padding: 6px 8px; border: 1px solid var(--line); border-radius: 6px; background: #fff; }
    .w form { display: flex; border: 2px solid var(--ink); border-radius: 10px; overflow: hidden; background: #fff; }
    .w input { flex: 1; min-width: 0; padding: 14px; border: 0; background: #fff; font-size: 17px; }
    .w form button { padding: 0 18px; border: 0; border-left: 2px solid var(--ink); background: var(--board); font-weight: 700; cursor: pointer; }
    .w .eg { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
    .w .eg button { padding: 6px 12px; border: 1px solid var(--line); border-radius: 999px; background: #fff; font-size: 14px; cursor: pointer; }
    .w h3 { font-size: 14px; font-weight: 700; margin: 22px 0 8px; }
    .w h3.ok { color: var(--green); }
    .w .top { border: 2px solid var(--ink); border-radius: 10px; padding: 16px; background: #fff; }
    .w .top b { display: block; font-size: 21px; line-height: 1.35; }
    .w .meta { color: #5a606b; font-size: 13px; overflow-wrap: anywhere; }
    .w .path { margin-top: 10px; padding: 8px 10px; background: #fff6d6; border-radius: 6px; font-size: 14px; }
    .w .open { display: block; margin-top: 12px; padding: 12px; border-radius: 8px; background: var(--blue); color: #fff; text-align: center; font-weight: 700; text-decoration: none; }
    .w .row { display: block; padding: 12px 2px; border-bottom: 1px solid var(--line); color: var(--blue); text-decoration: none; font-weight: 600; overflow-wrap: anywhere; }
    .w .row span { display: block; font-weight: 400; }
    .w .ranked { margin-top: 20px; }
    .w .status { display: inline-block; color: var(--green); font-weight: 700; }
    .w .status.unchecked { color: #944400; }
    .w .msg { margin-top: 16px; }
` });

  const select = el('select', {}, el('option', { value: 'auto', textContent: 'Auto · भाषा' }),
    ...Object.entries(TEXT).map(([value, t]) => el('option', { value, textContent: t.name })));
  select.value = picked;
  select.setAttribute('aria-label', 'Language');
  const place = el('select', { className: 'place' }, ...['', ...Object.keys(PLACES)].map(value => el('option', { value, textContent: PLACES[value] ?? '' })));
  const [savedState, savedPlace] = (opts.region || '').split('/');
  place.value = savedPlace === 'Village' ? (PLACES[savedState] ? savedState : '') : PLACES[opts.region] ? opts.region : '';
  place.setAttribute('aria-label', 'State');
  const locate = el('button', { type: 'button' });
  const village = el('input', { type: 'checkbox', checked: savedPlace === 'Village' }), villageText = el('span');
  // what the server is told: a village user is "UP/Village" (or "/Village" with no state yet)
  const here = () => village.checked ? place.value.split('/')[0] + '/Village' : place.value;
  const note = el('p', { className: 'note' });
  note.setAttribute('aria-live', 'polite');
  const input = el('input', { maxLength: 300 });
  const go = el('button');
  const form = el('form', {}, input, go);
  const examples = el('div', { className: 'eg' });
  const out = el('div');
  out.setAttribute('aria-live', 'polite');

  const host = url => new URL(url).hostname;
  const link = (className, url, ...kids) => el('a', { className, href: url, target: '_blank', rel: 'noopener' }, ...kids);

  function card(r, big, t) {
    const title = r.names ? r.names[lang] ?? r.names.en : r.title;
    const sub = r.names && lang !== 'en' ? `${r.names.en} · ${host(r.url)}` : host(r.url);
    const code = r.region ?? r.state;
    const where = code ? (PLACES[code] ?? code).split(' · ')[0] : '';
    const meta = el('span', { className: 'meta', textContent: where ? `${sub} · ${where}` : sub });
    if (typeof r.verified === 'boolean') {
      const [checked, unchecked] = LINK_STATUS[lang];
      meta.append(' · ', el('strong', {
        className: r.verified ? 'status' : 'status unchecked',
        textContent: r.verified ? '✓ ' + checked : unchecked,
        title: r.verified ? t.checked : t.directory,
      }));
    }
    if (!big) return link('row', r.url, title, meta);
    return el('div', { className: 'top' }, el('b', { textContent: title }), meta,
      ...(r.tip ? [el('p', { className: 'path', textContent: `${t.path} ${r.tip}` })] : []),
      link('open', r.url, t.open));
  }

  function render() {
    const t = TEXT[lang];
    input.placeholder = t.ph;
    input.setAttribute('aria-label', t.ph);
    go.textContent = t.go;
    locate.textContent = t.useLoc;
    villageText.textContent = t.village;
    place.options[0].textContent = t.allIndia;
    examples.replaceChildren(...t.eg.map(q => el('button', { type: 'button', textContent: q, onclick: () => { input.value = q; form.requestSubmit(); } })));
    out.replaceChildren();
    opts.onLang?.(lang, t, picked);
    if (!last) return;
    if (last.wait) return out.append(el('p', { className: 'msg', textContent: t.wait }));
    if (!last.res || last.res.error) return out.append(el('p', { className: 'msg', textContent: last.res?.error ?? t.off }));
    const { results, checked, directory = [], askPlace, missing } = last.res;
    if (missing) out.append(el('p', { className: 'warn', textContent: t.missing }));
    if (askPlace) out.append(el('p', { className: 'warn', textContent: t.pickPlace }));
    if (results) {
      if (results.length) {
        out.append(el('div', { className: 'ranked' },
          ...results.map((r, i) => card(r, i === 0 && !askPlace, t))));
      } else if (!missing) out.append(el('p', { className: 'msg', textContent: t.none }));
      return;
    }
    if (checked.length) out.append(el('h3', { className: 'ok', textContent: '✓ ' + t.checked }), card(checked[0], !askPlace, t), ...checked.slice(1).map(r => card(r, false, t)));
    if (directory.length) out.append(el('h3', { textContent: t.directory }), ...directory.map(r => card(r, false, t)));
    else if (!checked.length && !missing) out.append(el('p', { className: 'msg', textContent: t.none }));
  }

  select.onchange = () => {
    picked = select.value;
    lang = picked === 'auto' ? detectLang(input.value) : picked;
    render();
  };

  // Ask again when the place changes, so the answer on screen is never for the old place.
  function setPlace(region) {
    place.value = region;
    note.textContent = '';
    opts.onRegion?.(here());
    if (last) form.requestSubmit();
  }
  place.onchange = () => setPlace(place.value);
  village.onchange = () => setPlace(place.value);
  locate.onclick = () => {
    const fail = () => { note.textContent = TEXT[lang].locFail; };
    if (!navigator.geolocation) return fail();
    navigator.geolocation.getCurrentPosition(p => {
      const region = regionAt(p.coords.latitude, p.coords.longitude);
      region ? setPlace(region) : fail();
    }, fail, { timeout: 10000, maximumAge: 600000 });
  };

  form.onsubmit = async e => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    if (picked === 'auto') lang = detectLang(q);
    const mine = last = { wait: true };
    render();
    let res;
    try { res = await ask(q, here()); } catch { res = null; }
    if (last !== mine) return; // a newer question is running
    last = { res };
    render();
  };

  root.append(style, el('div', { className: 'w' }, el('div', { className: 'bar' }, place, locate, select), el('label', { className: 'village' }, village, villageText), note, form, examples, out));
  render();
}
