# Sarkari Seva Sahayak · सरकारी सेवा सहायक

Ask for a government service in your own words (Marathi, Hindi, English, or Indian languages typed in English letters) and get the official page.

Government websites are long menus in formal language. Someone who wants to pay a water bill should be able to type "pani bill kasa bharaycha" and get one button.

## What it does

- **Web app (computer and phone):** matches your question to a hand-picked list of common services (`catalogue.json`): Aadhaar, driving licence, PF, voter ID, GST, income tax, passport, Maharashtra certificates, BMC services and national schemes.
- **Chrome extension:** a floating "Ask" button on government websites that searches the same list.

Under those checked links it also searches **10,345 websites from the Government of India web directory** (igod.gov.in, saved in `data/`), shown separately and marked "not checked", because many of them are home pages.

For the checked list it answers with one card when one result is clearly ahead, up to three when they are close, and "no good match" otherwise. It never writes text; it only picks links.

Results and screen text appear in the language of the question: English, Hindi, Marathi, Gujarati, Tamil, Telugu, Kannada, Malayalam, Bengali and Punjabi. The language is picked from the script and a few common words, or from the menu. The names are written in advance in `names.json`; no translation model runs.

**Location.** Choose your state, or press "Use my location". Certificates, land records and city services then come from your own state, and the app says so when it has none. A state or city named in the question wins. The state is worked out on your device from the nearest city (it can be wrong near borders), and only the state, never your coordinates, is sent to the server. Checked local services cover Mumbai, Maharashtra, Uttar Pradesh, Rajasthan, Gujarat, Karnataka, Tamil Nadu and Delhi (certificates only); the directory covers all 36 states and union territories. "Use my location" works on `localhost` and HTTPS, not on a phone opening the laptop's IP address; use the menu there.

## Run it

Needs Node 20.6 or newer. No packages to install.

1. Create `.env`:
   ```
   PARAM_API_KEY=your-key
   PARAM_API_URL=https://.../v1/embeddings
   ```
2. If `directory.json` and `directory.bin` are missing, build the directory index once (a few minutes): `node --env-file=.env directory.mjs`
3. `node --env-file=.env server.mjs`
4. Open http://localhost:3000

The first start embeds the service list and saves it in `cache.json`.

**Extension:** open `chrome://extensions`, turn on Developer mode, choose "Load unpacked" and select the `extension` folder. Keep the server running.

**Phone on the same Wi-Fi:** set `HOST=0.0.0.0` in `.env`, restart, and open `http://<laptop-ip>:3000`.

## Every model call

The only model is **Param 2 Embedding** (`param2-embedding`). Calls are made by `embed()` in `search.mjs` and, to build the directory index, `embed()` in `directory.mjs`:

| Call | What is sent | Instruction |
|---|---|---|
| Service list (at start, then cached) | Each service name (10 languages) and its example phrasings | none |
| Directory index (built once) | Each website name, with its state, in batches of 32 | none |
| Each question | The question | "Retrieve text based on user query" |

`eval.mjs` reaches the model through the same code. `data/crawl-igod.mjs` collects the directory and calls no model. There are no LLMs, other embedding models, re-rankers, translation, speech or OCR services.

## How matching works

A service's score is the average similarity of its three closest phrasings to the question. The cut-off scores are at the top of `search.mjs`.

Directory entries are compared by name only, using the first 512 numbers of each vector to keep the index small. Up to two from your state and two national ones are shown; the cut-offs are in `directory.mjs`. The evaluation below measures the checked list, not the directory.

## Evaluation

`node --env-file=.env eval.mjs`, then the same with `./holdout.json` or `./languages.json`

| | `tests.json` (used for tuning) | `holdout.json` | `languages.json` (8 languages) |
|---|---|---|---|
| Right service ranked first | 33 / 37 | 16 / 17 | 14 / 14 |
| Right service shown (1 or 3 cards) | 35 / 37 | 17 / 17 | 14 / 14 |
| Off-topic questions rejected | 5 / 5 | 3 / 4 | none tested |

Read these with care: the sets are small and were written with AI help by the same author as the service list, so real users will likely do worse. The scoring rule and cut-offs were chosen using the first set only.

Known failures: "vadil gele, tyancha dakhla pahije" (death certificate) goes to caste certificate, "majhya kutryachi nondani" (dog licence) is missed, and "shetjaminicha record kuthe milel" ranks the 7/12 extract first but below the cut-off. Certificates that all use the word "dakhla" are easy to confuse.

## Limits

- Directory results match website names, not their contents, so everyday words can miss ("ration card" in English finds nothing for Kerala).

- Many government forms sit behind a login or a state choice, so no direct link exists. Those cards open the closest public page and show which buttons to press.
- The translated names have not been checked by native speakers.
- The extension talks to a server on your own computer.
- Questions are sent to the embedding API.

## Credits

Code, the service list, example phrasings and test questions were drafted with an AI coding tool.
