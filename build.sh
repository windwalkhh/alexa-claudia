#!/bin/sh
# Baut lambda.zip für AWS Lambda (Python 3.13, x86_64). Lädt Pakete von PyPI.
set -eu
cd "$(dirname "$0")"
rm -rf build lambda.zip
python3 -m pip install -r lambda/requirements.txt --target build \
  --platform manylinux2014_x86_64 --python-version 3.13 --only-binary=:all:
cp lambda/lambda_function.py build/
(cd build && zip -qr ../lambda.zip .)
echo "Fertig: $(pwd)/lambda.zip"
