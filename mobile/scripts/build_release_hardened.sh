#!/usr/bin/env bash
set -euo pipefail

# Hardened obfuscated release builds (Section 4 of Blueprint)
API_BASE_URL="${API_BASE_URL:-https://api.cbudgets.uk}"
ENFORCE_SSL_PINNING="${ENFORCE_SSL_PINNING:-true}"
CERT_SHA256_PINS="${CERT_SHA256_PINS:-}"

mkdir -p debug-info/android debug-info/ios

echo "Building obfuscated Android AppBundle..."
flutter build appbundle --release \
  --obfuscate \
  --split-debug-info=./debug-info/android \
  --dart-define=API_BASE_URL="${API_BASE_URL}" \
  --dart-define=ENFORCE_SSL_PINNING="${ENFORCE_SSL_PINNING}" \
  --dart-define=ALLOWED_CERT_SHA256_PINS="${CERT_SHA256_PINS}"

echo "Building obfuscated Android APK..."
flutter build apk --release \
  --obfuscate \
  --split-debug-info=./debug-info/android \
  --dart-define=API_BASE_URL="${API_BASE_URL}" \
  --dart-define=ENFORCE_SSL_PINNING="${ENFORCE_SSL_PINNING}" \
  --dart-define=ALLOWED_CERT_SHA256_PINS="${CERT_SHA256_PINS}"

echo "Done. Keep ./debug-info symbols offline for crash symbolication (never commit)."
