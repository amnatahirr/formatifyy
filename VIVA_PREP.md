# Formatify — Final Evaluation (Viva) Preparation

Har jawab aap ke apne code aur results se liya gaya hai. Numbers yaad karne ki zaroorat nahi:
file ka path saath likha hai, viva mein wahi file khol kar dikha sakti hain.

---

## Part A — Viva se pehle kaunsi files khol kar rakhni hain

### 1. Demo ke liye (zaroori)
| Kya | File / jagah | Kyun |
|---|---|---|
| Server start | `run_backend.sh` | Demo se 10 minute pehle chala dein (models load hone mein waqt lagta hai) |
| API page | `http://localhost:8000/docs` | "Backend kahan hai?" pooche to yeh dikhayein |
| App | `executable/Formatify.apk` ya macOS app | Live demo |
| Demo logins | `CREDENTIALS.md` | Student / supervisor / admin accounts |
| Ghalat formatting wali sample report | `backend/test_docx/` | Upload karke issues dikhane ke liye |
| Ek unethical image wali test report | (khud bana lein: ek gun/weapon image daal kar) | Image ethics live dikhane ke liye |
| Exported corrected file | `outputs/export_1.docx` | Agar export live fail ho to backup |
| Demo screen recording | (khud record karein) | Wi-Fi ya server fail ho to backup |

### 2. ML defend karne ke liye (sab se zyada sawal yahin se aate hain)
| Model | Results file | Code |
|---|---|---|
| Image ethics (CLIP + Logistic Regression) | `brain/ml/results/ethics/IMAGE_ETHICS_SUMMARY.md`, `brain/ml/results/ethics_v6_metrics.csv`, `brain/ml/results/ethics_confusion_matrix.png` | `brain/ml/ethics/train_ethics_v6.py`, `backend/functions/image_ethics.py` |
| Heading detection (XGBoost) | `brain/ml/results/headings_comparison.md`, `brain/ml/results/headings_v3/comparison.md` | `brain/ml/headings/training/train_headings_v4.py`, `backend/functions/heading_local.py` |
| Grammar (fine-tuned flan-t5-base) | `brain/ml/results/grammar/summary_*.json` | `brain/ml/grammar/training/train_t5_grammar.py`, `backend/functions/grammar_local.py` |
| Image ↔ heading relevance | `results/image_rel_clean/comparison.md` | `brain/ml/image_rel/s3_train.py` |
| Paragraph ↔ heading relevance | `results/para_rel/comparison.md` | `brain/ml/para_rel/` |
| Plagiarism (MinHash + FAISS) | — | `backend/plagiarism/config.py`, `backend/plagiarism/detector.py` |

### 3. Architecture / design ke liye
| Kya | File |
|---|---|
| Database (39 tables, ERD isi se banayein) | `database/schema_and_seed.sql` |
| API endpoints (~214) | `backend/main.py`, `backend/routes/` |
| Analysis pipeline | `backend/pipeline/` (parser → batcher → dispatcher → aggregator) |
| Local vs API switch | `backend/engine.py` |
| Auth | `backend/auth_jwt.py`, `backend/database.py`, `backend/crypto_utils.py` |
| Multi-tenancy | `backend/middleware/org_middleware.py` |

### 4. Testing (CLO 3) ke liye
| Kya | File |
|---|---|
| Unit/integration tests | `backend/tests/` (31 files), `backend/tests_full/` |
| Feature-wise test scenarios | `FUNCTIONAL_TEST_SUMMARY.md` |
| Formal Test Plan + Test Case table | **Abhi nahi hai — banana hai** (Part C dekhein) |

---

## Part B — Possible sawal aur jawab

### 1. Problem aur Scope

**Q1. Aap ka project kya karta hai, ek minute mein?**
Formatify FYP reports ko university template ke against check aur format karta hai. Student `.docx`/`.pdf` upload karta hai; system fonts, margins, headings, cover page, TOC, captions, missing sections, grammar, plagiarism, image ethics aur image/paragraph relevance check karta hai, aur corrected `.docx` export karta hai. Supervisor aur admin groups, milestones, deadlines, templates aur submissions manage karte hain.

**Q2. Yeh problem real kyun hai?**
Har semester reports formatting ki wajah se wapas aati hain, aur supervisors yeh cheezein haath se check karte hain. Yeh repetitive kaam hai jo automate ho sakta hai, taake supervisor content par focus kare.

**Q3. Yeh "complex computing problem" kyun hai?**
- Har student ka document alag structure ka hota hai; headings ki styling ghalat ya missing hoti hai, isliye sirf style dekh kar heading nahi pehchani ja sakti (isi liye ML model banaya).
- Paanch alag ML tasks: heading classification, grammar correction, image ethics, image relevance, paragraph relevance.
- Plagiarism ke liye do-stage hybrid system (lexical + semantic + web).
- Multi-tenant system: kai universities, har ek ke apne templates, roles aur modules.
- Real-time collaboration (WebSocket, merge, conflicts) aur cross-platform app.

**Q4. Market mein Grammarly / Turnitin hain, aap alag kaise hain?**
Grammarly sirf grammar dekhta hai aur Turnitin sirf plagiarism. Koi bhi university ke FYP template (cover page, margins, heading numbering, TOC, captions, required chapters) check nahi karta, aur na hi supervisor workflow (milestones, deadlines, review comments) deta hai. Formatify yeh sab ek jagah karta hai aur zyada tar models **offline** chalte hain, isliye student ka data bahar nahi jaata. Turnitin ka licence bhi mehenga hai.

**Q5. Scope mein kya nahi hai?**
Sirf English documents. Turnitin integration nahi (licence cost). Drugs/self-harm images ka trained model nahi (public data nahi mila).

### 2. Technology choices

**Q6. FastAPI kyun, Django/Flask kyun nahi?**
FastAPI async hai (ML aur file processing lambi chalti hai, server block nahi hota), Pydantic se automatic validation aur `/docs` par automatic Swagger milta hai. Django is project ke liye zyada bhaari tha; Flask mein async aur validation khud likhna padta.

**Q7. Flutter kyun?**
Ek codebase se Android aur macOS dono apps ban jaati hain. State management Provider se hai.

**Q8. SQLite kyun, PostgreSQL kyun nahi?**
Setup zero hai, ek file mein poora DB, demo aur submission aasan. Limitation: bohat zyada concurrent writes par slow ho sakta hai. Future work mein PostgreSQL par shift karna hai; schema SQL standard hai isliye migration mushkil nahi.

**Q9. Kaunsi libraries use hui hain?**
python-docx, PyMuPDF, pdfplumber (parsing); PyTorch + Transformers (CLIP, flan-t5, cross-encoder); XGBoost; scikit-learn; sentence-transformers + FAISS + datasketch (plagiarism); APScheduler (reminders); cryptography (encryption); argostranslate (offline translation).

**Q10. Aap ne khud kya banaya aur kya library se liya?**
Libraries ne building blocks diye (CLIP, T5, XGBoost). Hum ne khud: 265 reports ka dataset parse aur label kiya, heading features design kiye, 5 models train/evaluate kiye, ethics ke liye hard negatives aur leakage check banaye, plagiarism pipeline design ki, saari formatting rules engine, pipeline, aur poora backend/app.

### 3. Machine Learning — Image Ethics

**Q11. Kya yeh aap ka apna model hai?**
Haan. CLIP (`openai/clip-vit-base-patch32`) frozen hai aur sirf har image ka 512-number embedding deta hai. Us ke upar Logistic Regression classifier hum ne apne labelled data par train kiya. Is technique ko **transfer learning / linear probing** kehte hain. Yeh fine-tuning nahi hai.

**Q12. Data kahan se aaya?**
Safe: hamari apni 265 FYP reports ki images (18,036 mein se 4,373 unique). Sexual: HuggingFace public dataset (552). Weapons: HuggingFace `Subh775/WeaponDetection` (~1,270, cc-by-4.0). Hard negatives: medical images (ImageNet) aur 37 qisam ki outdoor scenes (Places365).

**Q13. Accuracy kitni hai?**
v6 (deployed): accuracy **98.0%**, unsafe recall **98.2%**, safe reports par false alarm **0.2%**, medical par 2.8%, outdoor par 0.3%. 6 alag random splits ka average, variation sirf ±0.1%.
(File: `brain/ml/results/ethics_v6_metrics.csv`)

**Q14. 98% bohat zyada hai, data leak to nahi hua?**
Pehle 99.1% aaya tha jo galat tha. Hum ne pakda ke 13,663 images duplicate thin. Duplicates hataye, 98% se zyada similar test images nikaal diye, aur reports ke hisaab se split kiya (ek report ki saari images ya train mein ya test mein). Phir 6 seeds ka average liya. Honest number 98.0% hai.

**Q15. Fine-tune kyun nahi kiya?**
Sirf ~4,000 clean images thin; 88 million parameters fine-tune karne se overfitting hoti. Wahi CLIP image relevance bhi use karta hai, fine-tune karne se woh kharab hota. GPU bhi chahiye tha.

**Q16. Training kyun zaroori thi, CLIP zero-shot kaafi nahi tha?**
Zero-shot CLIP medical photos mein se 46.5% aur outdoor photos mein se 34% ko galat unsafe kehta tha. Trained v6 mein yeh 2.8% aur 0.3% reh gaya.

**Q17. Threshold 0.5 kyun?**
0.4, 0.5, 0.55, 0.6 try kiye. 0.5 par recall utni hi rehti hai aur false alarm sab se kam. 0.4–0.5 ke "shak" wale zone mein BLIP caption ke keywords se confirm karte hain.

**Q18. Kamzoriyan?**
Drugs/self-harm/hate ka trained model nahi (keyword engine par hai). Threshold test numbers dekh kar choose hua, alag validation set nahi tha, isliye numbers thode optimistic ho sakte hain.

### 4. Machine Learning — Heading Detection

**Q19. Headings kaise detect hoti hain?**
XGBoost classifier har line ko 5 classes mein daalta hai: H1, H2, H3, Body, Caption. Features: word count, title-case ratio, numbering level ("2.1.3"), colon/period, "Chapter" word, pichli aur agli line ki info, document mein position, waghera. App mein v4 chal raha hai (`HEADINGS_V3_MODEL_PATH=models/headings_xgb_v4.json`).

**Q20. Rules se kaam ho jata, ML kyun?**
Jab document mein formatting sahi ho, rules aur ML barabar hain (macro-F1 0.924). Lekin asal problem woh reports hain jahan student ne bold/font size nahi lagaya. "Stripped" test (saari formatting hata kar) par rules 0.801 par gir jaate hain (H1 F1 sirf 0.347), jabke hamara v3 model **0.892** deta hai kyunke woh text aur context se seekhta hai.
(File: `brain/ml/results/headings_v3/comparison.md`)

**Q21. Test data kya tha?**
395 lines haath se label ki gayin, sirf test projects se (training projects se koi line nahi). Leakage check pass hua.

**Q22. Model ko confidence kam ho to?**
Confidence 0.70 se kam ho to woh line Claude se double-check hoti hai (`backend/functions/heading_local.py`). Yeh optional fallback hai; API na ho to local result hi use hota hai.

### 5. Machine Learning — Grammar

**Q23. Grammar kaise check hoti hai?**
Hybrid: pehle pyspellchecker spelling dekhta hai (FYP technical words ki whitelist ke saath), phir hamara fine-tuned **flan-t5-base** model sentence correct karta hai. Training data: hamari reports ke sentences, LanguageTool se saaf kiye, phir synthetic errors daale (missing article, verb agreement, repeated word, waghera).

**Q24. Accuracy?**
Hand-labelled sentences par F0.5 ≈ **36%**. Synthetic test par hamara model 71.7% errors fix karta hai, jabke original flan-t5-base sirf 8.7%. Isliye output sirf **suggestion** hai, kabhi auto-apply nahi hota.
(Files: `brain/ml/results/grammar/summary_*.json`)

**Q25. 36% kam nahi?**
Grammar correction mushkil task hai aur F0.5 strict metric hai (ghalat correction ko zyada saza deta hai). Hum ne jaan boojh kar precision ko priority di taake student ka sahi sentence ghalat na bane. Model fail ho to spell-checker par fallback hai; analysis kabhi grammar ki wajah se fail nahi hota.

**Q26. Speed?**
CPU par ~1.5 second per sentence, har sentence cache hota hai, aur background job mein chalta hai taake app freeze na ho.

### 6. Machine Learning — Relevance

**Q27. Image relevance kya hai?**
Check karta hai ke image apni heading/section se related hai ya nahi. Hamara trained scorer AUC **0.83** deta hai, jabke CLIP zero-shot 0.73. (File: `results/image_rel_clean/comparison.md`)

**Q28. Paragraph relevance?**
Check karta hai ke paragraph apni heading ke neeche fit hota hai ya nahi. Hamara **fine-tuned cross-encoder** AUC **0.92** deta hai, jabke pretrained zero-shot 0.80 aur MiniLM 0.80. Test reports training mein nahi thin. (File: `results/para_rel/comparison.md`)

### 7. Plagiarism

**Q29. Plagiarism kaise detect hoti hai?**
Do stages (`backend/plagiarism/config.py`):
1. **Local (offline):**
   - Exact/near-copy: 5-word shingles → MinHash (128 permutations) → LSH. Jaccard ≥ 0.5 par flag.
   - Paraphrase: `all-MiniLM-L6-v2` embeddings → FAISS search. Cosine ≥ 0.85 par flag.
2. **Web verification:** sirf sab se suspicious sentences (score > 0.6, top 8, max 10 API calls) Google Custom Search par check hote hain. Is se cost control hoti hai.

**Q30. Kis ke against check hota hai?**
Pichle FYP reports ka corpus (`backend/plagiarism/fyp_corpus/`) aur web.

**Q31. Common phrases (jaise "This chapter describes...") ka kya?**
Jo sentence 3 ya zyada alag reports mein mile, usay boilerplate maan kar count nahi karte. References, Declaration, Acknowledgement, TOC jaise sections aur quotes (60%+ quotation marks mein) bhi exclude hain.

**Q32. Turnitin jitna accurate hai?**
Nahi, aur yeh claim nahi karte. Turnitin ke paas billions documents hain. Hamara focus university ke apne pichle FYPs se copy pakadna hai, jo Turnitin ke paas aksar nahi hote.

### 8. Formatting & Export

**Q33. Formatting rules kahan se aate hain?**
Admin template upload/configure karta hai; rules DB mein save hote hain (`backend/template_logic/`). Template change ho to code change nahi karna padta, sirf admin panel se rules badalte hain.

**Q34. Kya kya auto-fix hota hai?**
Fonts, sizes, margins, heading styles aur numbering, cover page aur front-matter generation, TOC / List of Figures / List of Tables, figure aur table captions aur numbering, table formatting. Export `.docx` mein, LaTeX export bhi hai (`backend/services/latex_export.py`).

**Q35. Missing sections kaise pata chalte hain?**
Detected headings ko template ke required chapters se match kiya jaata hai (`backend/missing_sections.py`).

### 9. Security & Ethics (CLO 1)

**Q36. Authentication kaise hai?**
JWT (HS256), 7 din expiry, secret `.env` se aata hai, code mein hardcoded nahi. Google aur GitHub OAuth login bhi hai. Roles: student, supervisor, admin, super-admin.

**Q37. Passwords kaise store hote hain?**
SHA-256 hash ke saath (`backend/database.py`). ⚠️ **Kamzori:** salt fixed hai aur SHA-256 password ke liye slow hash nahi hai. Agar poocha jaye to imandari se kahein: "Future work mein bcrypt/Argon2 par shift karna hai." (Behtar: viva se pehle bcrypt laga dein.)

**Q38. Sensitive data?**
Data at rest Fernet (AES-128 + HMAC) se encrypt hota hai, key `.env` mein (`backend/crypto_utils.py`). Submission zip mein secrets aur real user data nahi (`make_submission.sh`).

**Q39. Ek university doosri ka data dekh sakti hai?**
Nahi. Har request ke saath organization resolve hoti hai (JWT / `X-Org-Code`) aur saari queries `org_id` se filter hoti hain (`backend/middleware/org_middleware.py`).

**Q40. Students ki images/documents bahar jaate hain?**
Image ethics, image relevance, grammar, headings aur local plagiarism sab offline hain. Web plagiarism mein sirf kuch suspicious sentences jaate hain, poora document nahi. Optional LLM fallback (`ENGINE=api`) ke ilawa koi data bahar nahi jaata.

**Q41. Datasets ka ethical use?**
NSFW aur weapon images kisi ne khol kar nahi dekhin; script ne sirf embeddings nikaale aur asli images delete kar di gayin. Git mein sirf numbers (`.npy`) hain. Weapons dataset cc-by-4.0 licence ka hai.

**Q42. Aap ka product ethics ko kaise promote karta hai?**
Plagiarism detection academic honesty ke liye, aur image ethics unethical content ko report mein jaane se rokti hai.

### 10. AI API dependency (evaluators zaroor poochte hain)

**Q43. Kya yeh sirf ChatGPT/Claude ka wrapper hai?**
Nahi. `backend/engine.py` mein ek switch hai: `ENGINE=local` par hamare trained models chalte hain (yahi abhi set hai). Claude sirf tab use hota hai jab local model ka confidence threshold se kam ho. Paanch apne trained models hain, har ek ka apna train/test evaluation hai.

**Q44. Internet na ho to?**
Local models chalte rehte hain. Sirf web plagiarism aur optional LLM fallback skip hote hain; analysis fail nahi hota.

### 11. Performance & Scalability

**Q45. 100 students ek saath upload karein to?**
Analysis background job mein chalta hai aur progress app ko stream hoti hai, isliye request timeout nahi hoti. Grammar results cache hote hain, models startup par ek dafa load hote hain. Limitation: SQLite aur ek server. Scale karne ke liye: PostgreSQL, task queue (Celery/Redis) aur multiple workers.

**Q46. Ek report check hone mein kitna time lagta hai?**
⚠️ Viva se pehle khud ek 60–80 page report par time note karein. Yeh sawal aksar aata hai.

### 12. Testing (CLO 3)

**Q47. Testing kaise ki?**
- **Unit tests:** pytest, `backend/tests/` mein 192 tests (cover page, file validation, grammar, headings, upload, auth, waghera).
- **Integration tests:** `backend/tests_full/` (API end-to-end: auth, admin, pipeline, benchmark).
- **ML evaluation:** har model ka alag held-out test set, hand-labelled gold sets, aur baselines se comparison.
- **System / UAT:** demo users ke saath poora flow.

**Q48. Kya saare tests pass hain?**
⚠️ **Abhi 183 pass aur 9 fail hain** (cover page 4, upload validation 2, heading detection 2, grammar 1). Viva se pehle inhein theek karein, kyunke examiner `pytest` chalwa sakte hain.

**Q49. Black-box testing ka example?**
Corrupted `.docx` ya empty file upload karo → 422 error aana chahiye. Ghalat role (student) admin endpoint call kare → 403. Template change karke wahi report → naye rules ke mutabiq issues.

**Q50. Edge cases?**
Empty file, corrupted file, 100+ page report, sirf images wali report, bina headings wali report, password-protected PDF, non-English text.

### 13. Report & Presentation (CLO 4, 5)

**Q51. Apni report Formatify se check ki?**
Haan kahein, aur karke dikhayein. Yeh strong impression deta hai.

**Q52. Future work?**
Drugs/self-harm images ke liye trained model, bcrypt passwords, PostgreSQL + task queue, Urdu documents support, grammar model ko zyada data par train karna, LMS integration.

**Q53. Team mein kis ne kya kiya?**
Har member ka module clear ho, lekin har member poora flow samjha sake.

---

## Part C — Viva se pehle kya theek karna hai

1. **9 failing tests** theek karein (`cd backend && python3.11 -m pytest tests -q`).
2. **Plagiarism corpus:** `backend/plagiarism/fyp_corpus/` mein abhi sirf README hai. Demo se pehle pichli reports daal kar index banayein (`backend/scripts/build_corpus.py`), warna plagiarism hamesha 0% aayega.
3. **Paragraph relevance local model:** `brain/ml/models/para_rel_v1/` folder nahi mila. Iske baghair local engine Claude par fallback karta hai. Model folder wahan rakhein.
4. **Password hashing** bcrypt par shift karein (ya kamzori ke taur par tayyar rahein).
5. **Formal Test Plan document** banayein: scope, test types, environment, entry/exit criteria, aur test case table (ID, description, input, expected, actual, pass/fail). `FUNCTIONAL_TEST_SUMMARY.md` se cases le sakti hain.
6. **Timing note karein:** ek badi report kitne second mein check hoti hai.
7. **Backup demo video** record karein.
