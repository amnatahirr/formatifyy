#!/usr/bin/env bash
# ---------------------------------------------------------------
#  Formatify — create the clean FYP submission package
#
#  Usage:  ./make_submission.sh                 (without the 950 MB grammar model)
#          ./make_submission.sh --with-grammar-model
#
#  Result: submission/Formatify_FYP/  and  submission/Formatify_FYP.zip
#
#  Copies ONLY what is needed to set up and run the software.
#  Left out on purpose: secrets (.env), the live database with real
#  users (formatify.db), uploads/outputs, build caches, virtual envs,
#  ML training data (brain/ml/data ~8 GB) and old/debug files.
#  Nothing in the project folder is changed or deleted.
# ---------------------------------------------------------------
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
OUT="$ROOT/submission"
PKG="$OUT/Formatify_FYP"
WITH_T5=0
[ "$1" = "--with-grammar-model" ] && WITH_T5=1

rm -rf "$PKG" "$OUT/Formatify_FYP.zip"
mkdir -p "$PKG"

COMMON_EXCLUDES=(
  --exclude '.DS_Store' --exclude '__pycache__/' --exclude '*.pyc'
  --exclude '.venv/' --exclude 'venv/' --exclude '.env' --exclude '*.db'
  --exclude '.pytest_cache/' --exclude '.idea/' --exclude '.vscode/'
)

echo ">> Root documents and scripts"
for f in README.md SETUP_GUIDE.md CREDENTIALS.md FUNCTIONAL_TEST_SUMMARY.md \
         setup_backend.sh setup_backend.bat run_backend.sh run_backend.bat \
         build_app.sh make_submission.sh .gitignore; do
  [ -e "$ROOT/$f" ] && cp "$ROOT/$f" "$PKG/"
done
rsync -a "${COMMON_EXCLUDES[@]}" "$ROOT/database/" "$PKG/database/"

echo ">> Backend"
rsync -a "${COMMON_EXCLUDES[@]}" \
  --exclude '/uploads/' --exclude '/outputs/' --exclude '/_archive/' \
  --exclude '/.cache/' --exclude '/brain/' --exclude '/formatted/' --exclude '/dataset.csv' \
  --include '/plagiarism/*/README.md' --include '/plagiarism/*/.gitkeep' \
  --exclude '/plagiarism/fyp_reports_raw/*' \
  --exclude '/plagiarism/fyp_corpus/*' --exclude '/plagiarism/cache/*' \
  --include '/frontmatter/templates/cover_page_template.docx' \
  --include '/frontmatter/templates/project_info_template.docx' \
  --exclude '/frontmatter/templates/*' \
  "$ROOT/backend/" "$PKG/backend/"
# keep the (empty) runtime folders so the server can write into them
mkdir -p "$PKG/backend/uploads" "$PKG/backend/outputs" \
         "$PKG/backend/plagiarism/fyp_reports_raw" "$PKG/backend/plagiarism/fyp_corpus" \
         "$PKG/backend/plagiarism/cache"

echo ">> Frontend (Flutter source)"
rsync -a "${COMMON_EXCLUDES[@]}" \
  --exclude '/build/' --exclude '/.dart_tool/' --exclude '.flutter-plugins' \
  --exclude '.flutter-plugins-dependencies' --exclude 'Pods/' --exclude '.gradle/' \
  --exclude '*.iml' --exclude 'ephemeral/' \
  "$ROOT/frontend/" "$PKG/frontend/"

echo ">> ML code + trained models the app loads"
mkdir -p "$PKG/brain"
T5_EXCLUDE=(--exclude '/models/t5_grammar_v3/')
[ $WITH_T5 = 1 ] && T5_EXCLUDE=()
rsync -a "${COMMON_EXCLUDES[@]}" \
  --exclude '/data/' --exclude '/results/' \
  --exclude '/models/t5_grammar_own/' --exclude '/models/t5_grammar_pub/' \
  "${T5_EXCLUDE[@]}" \
  "$ROOT/brain/ml/" "$PKG/brain/ml/"

if [ -d "$ROOT/executable" ]; then
  echo ">> Executables"
  rsync -a --exclude '.DS_Store' "$ROOT/executable/" "$PKG/executable/"
fi

echo ">> Zipping ..."
( cd "$OUT" && rm -f Formatify_FYP.zip && zip -qr Formatify_FYP.zip Formatify_FYP )

echo ""
echo "Package folder : $PKG  ($(du -sh "$PKG" | cut -f1))"
echo "Zip file       : $OUT/Formatify_FYP.zip  ($(du -sh "$OUT/Formatify_FYP.zip" | cut -f1))"
if [ $WITH_T5 = 0 ]; then
  echo "NOTE: grammar model brain/ml/models/t5_grammar_v3 (~950 MB) was NOT included."
  echo "      Upload it to Google Drive and put the link in SETUP_GUIDE.md, or run"
  echo "      ./make_submission.sh --with-grammar-model"
fi
[ -d "$ROOT/executable" ] || echo "NOTE: no ./executable folder yet — run ./build_app.sh <SERVER_IP> first."
