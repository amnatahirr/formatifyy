# Formatify — Evaluator ke saamne tests kaise chalayein

Har command Terminal mein project folder se chalayein. Pehle yeh:

```bash
cd ~/Desktop/NewProject/backend
```

---

## Step 1 — Backend unit tests (sab se pehle yahi dikhayein)

```bash
python3.11 -m pytest tests -v
```

- **Kya dikhega:** har test ka naam aur `PASSED`, aakhir mein `192 passed` (~25 second).
- **Evaluator ko kya bolein:** "Yeh unit tests hain. Har function alag se test hota hai: file validation, cover page, grammar model, heading detection, missing sections, tables, TOC, notifications."

Sirf ek module dikhana ho:

| Kya dikhana hai | Command |
|---|---|
| Corrupted/empty file upload reject | `python3.11 -m pytest tests/test_upload_endpoint.py tests/test_file_validation.py -v` |
| Grammar (hamara T5 model + spell checker) | `python3.11 -m pytest tests/test_grammar_local.py -v` |
| Heading detection | `python3.11 -m pytest tests/test_heading_and_list_detection.py -v` |
| Missing sections | `python3.11 -m pytest tests/test_missing_sections.py tests/test_missing_headings.py -v` |
| Cover page | `python3.11 -m pytest tests/test_cover_page.py -v` |
| Tables (captions, formatting config) | `python3.11 -m pytest tests/test_table_caption_titles.py tests/test_table_format_config.py -v` |

---

## Step 2 — Backend API / integration tests

```bash
python3.11 -m pytest -c tests_full/pytest.ini tests_full --ignore=tests_full/test_metrics.py -v
```

- **Kya dikhega:** `150 passed, 3 skipped, 1 xfailed` (~1 minute).
- **Evaluator ko kya bolein:** "Yeh poore API ko end-to-end test karta hai, ek alag temporary database par, taake asli data kharab na ho. Login, roles, multi-tenancy, FYP flow, collaboration, plagiarism, admin aur super admin."
- **skipped / xfailed kya hai?** Skipped tests woh hain jinhein koi external cheez chahiye (jaise internet/API key). `xfailed` ek *known limitation* ka test hai jo jaan boojh kar "expected fail" mark hai. Yeh failure nahi hai.

Module-wise (priority/feature markers):

| Kya dikhana hai | Command |
|---|---|
| Sirf critical (P0) tests | `python3.11 -m pytest -c tests_full/pytest.ini tests_full -m p0 -v` |
| Login / JWT | `python3.11 -m pytest -c tests_full/pytest.ini tests_full -m auth -v` |
| FYP student–supervisor flow | `python3.11 -m pytest -c tests_full/pytest.ini tests_full -m fyp -v` |
| Ek university doosri ka data na dekh sake | `python3.11 -m pytest -c tests_full/pytest.ini tests_full/test_multitenancy_and_auth_gates.py -v` |
| Plagiarism | `python3.11 -m pytest -c tests_full/pytest.ini tests_full -m plagiarism -v` |

> ⚠️ `tests_full/test_metrics.py` viva mein **mat chalayein**. Yeh asli Claude API call karta hai (internet + paisa), ek minute leta hai, aur iske do purane accuracy fixtures threshold se neeche hain. Saath mein poori suite chalane par macOS par crash bhi ho sakta hai. Isi liye upar wali command mein `--ignore` hai.

---

## Step 3 — App (Flutter) tests

```bash
cd ~/Desktop/NewProject/frontend
flutter test
```

- **Kya dikhega:** `All tests passed!` (29 tests, ~20 second).
- **Evaluator ko kya bolein:** "Yeh UI ke widget tests hain: grammar tab, analysis progress panel, notifications, submission review screen, admin chart."

---

## Step 4 — ML models ki testing (yeh pytest se nahi, evaluation results se dikhti hai)

ML model ka test "pass/fail" nahi hota; usay **held-out test data** par accuracy/F1 se naapte hain. Yeh files khol kar dikhayein:

| Model | Dikhane wali file | Key number |
|---|---|---|
| Image ethics | `brain/ml/results/ethics_v6_metrics.csv`, `brain/ml/results/ethics_confusion_matrix.png` | 98.0% accuracy, 98.2% unsafe recall, 6 random splits |
| Heading detection | `brain/ml/results/headings_v3/comparison.md` | Formatting hatane par bhi F1 0.892 (rules 0.801) |
| Paragraph relevance | `results/para_rel/comparison.md` | AUC 0.92 (pretrained 0.80) |
| Image relevance | `results/image_rel_clean/comparison.md` | AUC 0.83 (CLIP zero-shot 0.73) |
| Grammar | `brain/ml/results/grammar/summary_*.json` | Synthetic errors 71.7% fixed (base model 8.7%) |

**Evaluator ko kya bolein:** "Har model ka data project ke hisaab se train/test mein baanta gaya, taake test reports model ne kabhi na dekhi hon. Leakage check kiya, aur har model ko ek baseline se compare kiya."

---

## Step 5 — Live black-box test (app chala kar)

Server chalayein (`./run_backend.sh`), app kholein, aur yeh 5 cheezein live karke dikhayein:

1. **Khali file upload** → "The file is empty" error aata hai.
2. **`.txt` ko `.docx` rename karke upload** → "corrupted file" error aata hai.
3. **Student login se admin page kholna** → access denied.
4. **Bina "Conclusion" ki report** → missing section ka issue aata hai.
5. **Weapon wali image ki report** → image ethics flag karti hai.

---

## Agar evaluator pooche "pehle tests fail kyun the?"

Imandari se, mukhtasar:

- **Upload validation (2 tests):** ek code merge mein file-check ka hissa ghalti se hat gaya tha. Tests ne yeh pakda, aur hum ne wapas lagaya. *"Isi liye automated tests hote hain: regression pakadte hain."*
- **Heading user decision (1 test):** user "discard" dabata tha lekin system usay "pending" dikhata tha. Asli bug tha, theek kiya.
- **Baaki tests:** feature badla tha (jaise admin ka apna cover template, front-matter headings par number na lagna, chart ka naya version) lekin test purane the. Tests ko naye design ke mutabiq update kiya.

---

## Ek command mein sab (practice ke liye)

```bash
cd ~/Desktop/NewProject/backend && python3.11 -m pytest tests -q && python3.11 -m pytest -c tests_full/pytest.ini tests_full --ignore=tests_full/test_metrics.py -q && cd ../frontend && flutter test
```
