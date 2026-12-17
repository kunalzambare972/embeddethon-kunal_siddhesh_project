![Sarkari Seva Sahayak - multilingual government service search illustrated with a Telugu seed distribution query](extra/sarkari-seva-sahayak.png)

# Sarkari Seva Sahayak

**[Try the live demo](https://embeddathon2.onrender.com/)**


**Ask in your own language. Open the government service you need. Zero generated answer tokens.**

A farmer in Andhra Pradesh looking for seeds may have no reason to know the name *D-Krishi*. Searching for “farming” can lead to crop insurance, an agriculture department homepage, or a general information portal. The person needs the seed distribution page.

Sarkari Seva Sahayak turns a question into a ranked list of existing service links. It shows the destination domain, location and verification status before the user clicks. The URL comes from the directory, so a language model never has to invent a link or generate a paragraph of directions.

> **Example from the live evaluation**  
> Andhra Pradesh · Telugu · “నాకు వ్యవసాయం కోసం విత్తనాలు కావాలి.”  
> “I need seeds for farming.”  
> First result → [D-Krishi, Andhra Pradesh seed distribution](https://eseed.ap.gov.in) · Checked · 0.888 similarity

**Token use.** A typical search makes one call to [BharatGen Param 2 Embedding](https://bharatgen.com/models/text/param-2-embedding/). It processes the question as input tokens and returns a vector. The app generates **no answer tokens**. It performs matching locally and displays stored titles, URLs and optional navigation tips. Embedding calls still require connectivity and may consume API quota.
We use **FAISS** to store Param 2 embeddings in two indexes and search both for services that match your question. The app filters results by location and ranks them together by similarity.


[Run locally](#run-locally) · [22-language evaluation](#22-language-evaluation) · [Every model call](#every-model-call) · [Data and verification](#data-and-verification)

## Who it serves

People across India can find government services in their own language even when they do not know the official scheme name. The project includes a browser extension for people already navigating government websites.

## What users can do

- Find services such as an Aadhaar address update, a farmer registry, a pension application, a train booking or a local utility payment.
- Select a state or city, mention one in the question, or use the optional location button. A named place takes priority. Village mode filters out city-specific services.
- Open the top match or compare alternatives. A checked label records a prior destination review. An unchecked link may be a homepage, outdated, or unrelated. Check the domain before opening it.
- Search from a desktop or mobile browser, or use the optional Chrome extension on supported government websites.

The search model supports English and all 22 scheduled Indian languages. The interface and curated service titles have **10 display languages** — English, Hindi, Marathi, Gujarati, Tamil, Telugu, Kannada, Malayalam, Bengali and Punjabi. Static translations and script and word rules handle display language selection. Other directory titles use their stored names. The app does not translate the destination website.

## 22-language evaluation

On 17 December 2026, we ran **22 live searches**, one per scheduled Indian language, through the same Python search function used by the web app. Each case specified the question, location and expected service before the run. A hit required the expected English service name **and** its exact CSV URL. The ranking includes both checked and unchecked links.

| Measure | Result |
| --- | ---: |
| Expected service first | **19/22 (86.4%)** |
| Expected service in the first two | **22/22 (100%)** |
| Expected service in the first three | 22/22 (100%) |
| Keyword baseline first | 8/22 (36.4%) |
| Additional first-place matches over baseline | 11/22 (+50 percentage points) |

**Where it missed.** In Assamese and Odia the general Agri Stack Portal outranked the requested state farmer registry. In Sindhi, issuing an instant e-PAN outranked linking an existing PAN to Aadhaar. The intended destination was second in each case. These distinctions matter when a user expects the first button to complete a specific task.

### Questions and outcomes

The location code is the region supplied to search. The target links below come from the evaluated CSV. Rank 1 means that the first result matched the target.

| Language · region | Question submitted | Expected destination | First result | Rank of target |
| --- | --- | --- | --- | ---: |
| Assamese · AS | মই কৃষক হিচাপে নাম পঞ্জীয়ন কৰি কৃষক আইডি পাব বিচাৰোঁ। | [Assam Farmer Registry](https://asfr.agristack.gov.in) | Agri Stack Portal | 2 |
| Bengali · WB | অনলাইনে প্রতারণার শিকার হয়েছি, কোথায় অভিযোগ করব? | [Report online fraud or cyber crime](https://cybercrime.gov.in/) | Same as target | 1 |
| Bodo · AS | आं आधार कार्ड डाउनल'ड खालामनो लुबैयो। | [Download Aadhaar](https://myaadhaar.uidai.gov.in/genricDownloadAadhaar/en) | Same as target | 1 |
| Dogri · JK | मिगी जम्मू दा बिजली दा बिल भरना ऐ। | [Pay electricity bill (Jammu)](https://www.jpdcl.co.in/) | Same as target | 1 |
| Gujarati · GJ | મારી જમીનનો રેકોર્ડ ઑનલાઇન ક્યાં જોઈ શકું? | [Land records (Gujarat)](https://anyror.gujarat.gov.in/) | Same as target | 1 |
| Hindi · UP | मेरे आधार कार्ड पर पुराना पता है, इसे कैसे बदलूँ? | [Change address in Aadhaar](https://myaadhaar.uidai.gov.in/) | Same as target | 1 |
| Kannada · KA/Bengaluru | ಬೆಂಗಳೂರಿನಲ್ಲಿ ನನ್ನ ಮನೆಯ ನೀರಿನ ಬಿಲ್ ಪಾವತಿಸಬೇಕು. | [Pay water bill (Bengaluru)](https://bwsajala.karnataka.gov.in/bwssb_onlinepg/quickpay.aspx) | Same as target | 1 |
| Kashmiri · JK | مےٚ چھُ پاسپورٹ خٲطرٕ درخواست دِیُن۔ | [Apply for a passport](https://services1.passportindia.gov.in/forms/registration) | Same as target | 1 |
| Konkani · GA | म्हाका गोंयचें विजेचें बील भरपाचें आसा. | [Pay electricity bill (Goa)](https://www.goaelectricity.gov.in/pay-online/) | Same as target | 1 |
| Maithili · BR | हमरा अपन नाम मतदाता सूचीमे देखबाक अछि। | [Find your name in the voter list](https://electoralsearch.eci.gov.in/) | Same as target | 1 |
| Malayalam · KL | എന്റെ വീടിന്റെ കെട്ടിട നികുതി ഓൺലൈനായി അടയ്ക്കണം. | [Pay property tax (Kerala)](https://ksmart.lsgkerala.gov.in/ui/property-tax/quick-pay-tax/citizen) | Same as target | 1 |
| Manipuri · MN | ꯑꯩꯍꯥꯛꯅꯥ ꯇ꯭ꯔꯦꯟ ꯇꯤꯀꯦꯠ ꯕꯨꯛ ꯇꯧꯅꯤꯡꯏ꯫ | [Book a train ticket](https://www.irctc.co.in/nget/train-search) | Same as target | 1 |
| Marathi · MH | माझ्या शेताचा सातबारा उतारा कुठे मिळेल? | [7/12 land record (Maharashtra)](https://bhulekh.mahabhumi.gov.in/) | Same as target | 1 |
| Nepali · SK | मेरो ड्राइभिङ लाइसेन्सको म्याद सकियो, कसरी नवीकरण गर्ने? | [Renew driving licence](https://parivahan.gov.in/en/content/renewal) | Same as target | 1 |
| Odia · OD | ମୁଁ ଚାଷୀ ଭାବେ ପଞ୍ଜୀକରଣ କରି କୃଷକ ଆଇଡି ପାଇବାକୁ ଚାହୁଁଛି। | [Odisha Farmer Registry](https://odfr.agristack.gov.in) | Agri Stack Portal | 2 |
| Punjabi · PB | ਮੇਰੇ ਪੀਐੱਫ ਖਾਤੇ ਵਿੱਚ ਕਿੰਨੇ ਪੈਸੇ ਜਮ੍ਹਾਂ ਹਨ? | [Check PF balance (passbook)](https://passbook.epfindia.gov.in/MemberPassBook/Login) | Same as target | 1 |
| Sanskrit · DL | मम रेलयानस्य आरक्षणं निश्चितं वा इति पीएनआर सङ्ख्यया कथं जानामि? | [Check PNR status (train)](https://www.indianrail.gov.in/enquiry/PNR/PnrEnquiry.html) | Same as target | 1 |
| Santali · JH | ᱤᱧ ᱫᱚ ᱢᱚᱱᱨᱮᱜᱟ ᱡᱚᱵᱽ ᱠᱟᱨᱰ ᱧᱟᱢ ᱥᱟᱱᱟᱧ ᱠᱟᱱᱟ᱾ | [MGNREGA job card (rural work)](https://nrega.dord.gov.in/) | Same as target | 1 |
| Sindhi · RJ | مون کي پنهنجي پين ڪارڊ کي آڌار سان ڳنڍڻو آهي. | [Link PAN with Aadhaar](https://eportal.incometax.gov.in/iec/foservices/#/pre-login/bl-link-aadhaar) | Get an instant e-PAN | 2 |
| Tamil · TN/Chennai | சென்னையில் என் வீட்டுக்குச் சொத்து வரி செலுத்த வேண்டும். | [Pay property tax (Chennai)](https://chennaicorporation.gov.in/gcc/online-payment/) | Same as target | 1 |
| Telugu · AP | నాకు వ్యవసాయం కోసం విత్తనాలు కావాలి. | [D-Krishi - Aadhaar Enabled Seed Distribution System of Andhra Pradesh](https://eseed.ap.gov.in) | Same as target | 1 |
| Urdu · TS | میں اپنے اسپیڈ پوسٹ پارسل کا پتہ کیسے لگاؤں؟ | [Track a parcel or speed post](https://www.indiapost.gov.in/) | Same as target | 1 |

### Method and limits

The [fixed questions](evaluation/queries.json) and [recorded results](evaluation/results.json) include the region, expected destination, returned URLs, scores, checked status and first keyword result. The [evaluation runner](src/evaluate_languages.py) uses the live embedding API. It does not change the search index or tune thresholds using test answers.

The local keyword comparison uses the same location input and eligible CSV rows. It compares case-folded Unicode word sets against each name, English query, available translations and example phrases. It takes the best token Dice score per row, breaks ties by CSV order and returns no match when overlap is zero. It uses no AI. This is a basic lexical baseline, not a comparison against a tuned search engine.

These are AI-assisted example queries, one per language, without independent native-speaker validation. The set is too small to estimate accuracy for any individual language. It tests retrieval of known services. It does not measure off-topic rejection, website uptime, successful form completion or translation quality. The scores are similarities, not probabilities.

## Run locally

The Python app runs independently. The original Node project is archived in [src/legacy-node](src/legacy-node/) for reference.

Use Python 3.12. The backend runs on Flask and Waitress. The browser runs the bundled HTML and JavaScript. No Node.js, npm or frontend build is required.

**Already set up on Windows?** Double-click `src/start.cmd` or run `python -m src.sahayak.server` in an environment with the dependencies installed. Open [localhost:3000](http://localhost:3000). Stop the server with Ctrl+C. Only one process can use that port at a time.

**Fresh setup in PowerShell** from the project root

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/restore.py
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set `PARAM_API_URL` to the team’s embedding endpoint and `PARAM_API_KEY` to the team’s private key in `.env`. Never publish the real file. If you already use a Python environment, install the requirements there and skip creating another one. On macOS or Linux use `python3.12 -m venv .venv` and `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m src.sahayak.server
```

Run `python src/restore.py` once after cloning to assemble and verify the bundled FAISS indexes without embedding calls. Local startup without valid indexes can trigger a large batch of API calls.

### Render deployment

Select `main` when connecting the repository to a Render Blueprint. The root `render.yaml` selects a free Python service in Singapore. Supply `PARAM_API_URL` and `PARAM_API_KEY` through Render's environment settings. Never put their values in Git. The build verifies the bundled indexes. The service refuses to rebuild missing or stale indexes on the host. Anyone with access to the public search endpoint can consume the team's embedding quota.

For the optional extension, open `chrome://extensions`, enable Developer mode, select **Load unpacked** and choose [extension](src/extension/). Keep the server on port 3000. For a second web-only instance, set `$env:PORT = "3001"` before starting. The default host is loopback. On a trusted network, setting `HOST=0.0.0.0` allows phone access through the computer's LAN address. Keep the API-backed server private.

### Reproduce the evaluation

From the project root, use Python in the configured environment.

```powershell
python -m unittest discover -v
python -m src.evaluate_languages
```

The first command runs offline regression tests. The second sends the 22 questions to Param and replaces `evaluation/results.json` after a complete run. The table above records the 17 December run. For smaller legacy question sets, run `python -m src.sahayak.eval`, `python -m src.sahayak.eval holdout.json` or `python -m src.sahayak.eval languages.json`.

## How search works

1. **Index the directory.** The reviewed [all-links.csv](src/all-links.csv) contains 10,460 rows. The 115 catalogue services contribute 1,591 distinct names and phrases. The other 10,345 rows contribute 20,690 name and query vectors.
2. **Embed the question once.** Param converts the user's text to a 2,048-dimensional vector. The region is used locally. The browser estimates location from nearby cities and sends the selected region to the server, without raw coordinates.
3. **Search both indexes.** FAISS `IndexFlatIP` performs exact inner-product search. The service index uses the mean of the three strongest phrase matches per service. The directory uses the stronger of the name and English query matches.
4. **Apply location and confidence rules.** Catalogue services have a 0.61 minimum. The directory requires 0.65 for the selected state and 0.70 nationally. An equivalent local service can inherit a matching service's score from another region. For service-only results the app can show one confident answer at 0.68 with a 0.05 lead, or up to three alternatives.
5. **Show links in score order.** When directory hits are available, the app merges eligible candidates from both sources, keeps the strongest match per URL, and displays up to seven. Verification status never boosts a result. If nothing qualifies, the app can ask for a location or show that no match was found.

The API accepts `POST /api/search` with JSON such as `{"q":"I want plant seeds for farming","region":"AP"}`. The `results` array gives display order. Each item includes a URL, numeric score and `verified` flag. The `checked` and `directory` arrays support older clients.

## Every model call

**Param 2 Embedding is the only AI model used at runtime, indexing and evaluation.** All requests go through [Embeddings in common.py](src/sahayak/common.py), which sends an authenticated HTTPS POST to the configured BharatGen endpoint with model ID `param2-embedding`. Document batches contain up to 32 texts.

| Trigger | Text sent to Param | Instruction and frequency |
| --- | --- | --- |
| [Catalogue startup](src/sahayak/search.py) | Missing curated names, translations and example phrases | No instruction. Only uncached batches. |
| [CSV document indexing](src/sahayak/links.py) | Missing English search phrases and [directory names](src/sahayak/directory.py) without reusable vectors, optionally including the state | No instruction. At startup or during manual precomputation. |
| [Directory rebuild](src/sahayak/directory.py) | Website names from IGOD, with state for state-specific entries | No instruction. A manual rebuild embeds the whole list. |
| [Web or extension search](src/sahayak/search.py) | The submitted question | `Retrieve text based on user query`. One request on a successful first attempt. |
| [22-language evaluation](src/evaluate_languages.py) and [other tests](src/sahayak/eval.py) | Each test question through the same search function | Same query instruction. One request per question on a successful first attempt, plus any cache fills. |

Failed requests may be retried, up to three total attempts for live questions and catalogue phrases, five for CSV and directory indexing. There is no LLM, generative answer step, second embedding model, learned reranker, translation API, speech model or OCR model. FAISS, NumPy, SQLite, filtering and sorting run locally. The app stores document embeddings and does not save users' search embeddings. The optional crawler reads public IGOD pages separately from search.

## Data and verification

The current CSV labels **7,280 rows checked** and **3,180 unchecked**. A prior review cannot guarantee current safety or availability. Some services require login or further menu selections. [link-review.csv](src/link-review.csv) records earlier review issues and can lag subsequent CSV changes. The CSV is authoritative.

- Edit the UTF-8 CSV and restart the server. Preserve its six headers. The exact source label `checked list` marks a link checked. The name and website together identify a curated service. The English query adds a matching phrase. Location and type support regional and village filtering.
- [catalogue.json](src/catalogue.json) and [names.json](src/names.json) contain curated service examples, navigation tips and translations. `directory.json` and `directory.bin` provide reusable site-name vectors and metadata. Keep them together.
- `.faiss/services.faiss` and `.faiss/links.faiss` hold the two active indexes. `cache.json` and `.faiss/documents.sqlite3` cache document vectors. The app checks file hashes at startup. A status-only edit needs no new model calls when the document caches are intact.
- Stop the server before rebuilding. `python -m src.sahayak.links` precomputes CSV phrases. `python -m src.sahayak.crawl_igod` refreshes the raw CSVs in [data](src/data/). `python -m src.sahayak.directory` rebuilds the directory vectors. These operations leave the reviewed CSV unchanged.
- `python -m src.sahayak.export` writes a separate legacy Marathi-name export. Keep this file separate from the reviewed CSV.

## Credits

Built for the [BharatGen Embeddathon](https://bharatgen.com/events/embeddathon/). [BharatGen](https://bharatgen.com/models/text/param-2-embedding/) provides Param 2 Embedding. Public website listings come from the Government of India's [Integrated Government Online Directory](https://igod.gov.in/) and the linked public service portals. This project is independent of those agencies.

Open-source dependencies include [FAISS](https://github.com/facebookresearch/faiss), [NumPy](https://numpy.org/), [Flask](https://flask.palletsprojects.com/), [Waitress](https://docs.pylonsproject.org/projects/waitress/), [Requests](https://requests.readthedocs.io/), [python-dotenv](https://github.com/theskumar/python-dotenv), [truststore](https://truststore.readthedocs.io/) and [SQLite](https://sqlite.org/). See [requirements.txt](requirements.txt). AI coding tools assisted with code, sample phrasing, translations, documentation and test preparation. They do not run in the product.
