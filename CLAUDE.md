# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

SocialScore: a Python OSINT/computer-vision toolkit for image-based identity analysis and verification, aimed at PI/law-enforcement/security use cases. Given an image it extracts cryptographic hashes (MD5/SHA1/SHA256/SHA512), EXIF metadata (incl. GPS), perceptual hashes (ahash/phash/dhash/whash/colorhash), face detections and 128-d face encodings, and dominant colors. On top of that sit face comparison (anti-catfishing / dating-profile verification) and a planned social-network crawling + reputation-scoring system.

## Commands

```bash
# Setup (face_recognition needs dlib; on macOS: brew install cmake first)
pip3 install -r requirements.txt

# Analyze an image
python3 socialscore.py image.jpg
python3 socialscore.py image.jpg --json --output report.json
python3 socialscore.py image.jpg --no-cv                    # metadata only, skips CV
python3 socialscore.py image.jpg --guess-age --demographics # extra CV estimates

# Compare faces in two images (same person?)
python3 compare_faces.py photo1.jpg photo2.jpg

# Verify a dating profile photo against a reference photo
python3 verify_dating_profile.py ...   # see DATING_VERIFICATION.md for full flag usage
```

No test suite exists.

## Architecture

Flat scripts, three layers:

- **Core analysis**: `socialscore.py` (argparse CLI) — hashing, EXIF, face detection/encoding, perceptual hashing, color analysis. `--no-cv` gates the heavy `face_recognition`/dlib path.
- **Verification tools**: `compare_faces.py` and `verify_dating_profile.py` build on the same face-encoding approach for identity matching, age estimation, and demographic consistency checks.
- **Reputation system (partially built)**: `crawler.py` (multi-platform social network search), `database.py` (persistence), `score_calculator.py` (global reputation score). The intended full design is in `SOCIALSCORE_SYSTEM.md`.

## Docs

- `USAGE.md` — the real usage manual (the `README` file is only the original one-page project plan).
- `DATING_VERIFICATION.md` — anti-catfishing workflows and examples.
- `SOCIALSCORE_SYSTEM.md` — the end-to-end reputation-system design (face matching, 20+ platform crawling across US/EU/Asia, scoring).
