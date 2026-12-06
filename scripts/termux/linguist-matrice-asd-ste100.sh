#!/usr/bin/env bash
# Termux-native ASD-STE100 import through the existing Linguist Matrice CLI.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
SOURCE_PDF="$1"
RIGHTS_BASIS="$2"
AUTHORITY_REFERENCE="${3-}"

case "$RIGHTS_BASIS" in
  asd-member-association|aia-aiac-member|iccaia-member|customer-of-eligible-member|defense-ministry|airlines-for-america|airworthiness-authority|university-research-education|written-asd-authority) ;;
  *) echo "unsupported ASD-STE100 rights basis" >&2; exit 2 ;;
esac
if [ "$RIGHTS_BASIS" = "written-asd-authority" ] && [ -z "$AUTHORITY_REFERENCE" ]; then
  echo "written ASD authority requires a reference identifier" >&2
  exit 2
fi

if ! python3 -c 'import pdfplumber' >/dev/null 2>&1; then
  echo "Install the optional PDF parser: python3 -m pip install -r scripts/linguist/requirements-asd-ste100.txt" >&2
  exit 2
fi

if [ "$SOURCE_PDF" = "official" ]; then
  python3 "$ROOT/scripts/linguist/matrice_search.py" import-asd-ste100 \
    --fetch-official --rights-basis "$RIGHTS_BASIS" \
    --authority-reference "$AUTHORITY_REFERENCE"
else
  python3 "$ROOT/scripts/linguist/matrice_search.py" import-asd-ste100 \
    --pdf "$SOURCE_PDF" --rights-basis "$RIGHTS_BASIS" \
    --authority-reference "$AUTHORITY_REFERENCE"
fi
python3 "$ROOT/scripts/ci/validate_nomenclature_matrix.py"
python3 "$ROOT/scripts/linguist/matrice_search.py" validate
python3 "$ROOT/scripts/linguist/matrice_search.py" vocabulary-stats
