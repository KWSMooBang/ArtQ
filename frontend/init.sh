#!/bin/bash
set -e

echo "=== Harness Initialization ==="

if [ -f "pubspec.yaml" ]; then
  echo "=== Installing dependencies (flutter pub get) ==="
  flutter pub get

  echo "=== Analyze (flutter analyze) ==="
  flutter analyze

  echo "=== Tests (flutter test) ==="
  flutter test
else
  echo "No pubspec.yaml found yet."
  echo "feat-001 (Project Setup) has not been completed — see feature_list.json and docs/ARCHITECTURE.md."
fi

echo "=== Verification Complete ==="
echo ""
echo "Next steps:"
echo "1. Read feature_list.json to see current feature state"
echo "2. Pick ONE unfinished feature to work on"
echo "3. Implement only that feature"
echo "4. Re-run verification before claiming done"
