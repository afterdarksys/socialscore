# SocialScore - Computer Vision Image Analysis Tool

## Overview
SocialScore extracts metadata, hashes, and uses computer vision to analyze images for identity tracking and verification.

## Features

### Core Analysis
- **Cryptographic Hashes**: MD5, SHA1, SHA256, SHA512
- **EXIF Metadata**: Camera info, GPS coordinates, timestamps
- **Image Information**: Format, dimensions, file size

### Computer Vision (CV) Features
- **Face Detection**: Locate and extract facial features
- **Face Recognition**: Create unique encodings for face matching
- **Perceptual Hashing**: Find similar images (ahash, phash, dhash, whash, colorhash)
- **Color Analysis**: Extract dominant colors from images

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Note: face_recognition requires cmake and dlib
# On macOS:
brew install cmake

# If you encounter issues, you may need:
pip install cmake
pip install dlib
pip install face-recognition
```

## Usage

### Basic Image Analysis

```bash
# Analyze an image (includes all CV features)
python3 socialscore.py image.jpg

# Output as JSON
python3 socialscore.py image.jpg --json

# Save results to file
python3 socialscore.py image.jpg --output report.json

# Disable CV features (faster, metadata only)
python3 socialscore.py image.jpg --no-cv
```

### Face Comparison

Compare faces between two images to determine if they're the same person:

```bash
# Basic comparison
python3 compare_faces.py photo1.jpg photo2.jpg

# Strict matching (more conservative)
python3 compare_faces.py photo1.jpg photo2.jpg --strict

# Lenient matching (more permissive)
python3 compare_faces.py photo1.jpg photo2.jpg --lenient

# Custom tolerance (0.0 = identical, 1.0 = completely different)
python3 compare_faces.py photo1.jpg photo2.jpg --tolerance 0.55
```

## Output Explanation

### Cryptographic Hashes
- **MD5/SHA1/SHA256/SHA512**: Unique file fingerprints. Same file = same hash.
- **Use case**: Verify if two files are identical byte-for-byte.

### Perceptual Hashes
- **ahash (Average Hash)**: Fast, good for resized images
- **phash (Perceptual Hash)**: More robust, tolerates minor edits
- **dhash (Difference Hash)**: Good for gradient changes
- **whash (Wavelet Hash)**: Advanced, best for complex transformations
- **colorhash**: Focuses on color distribution
- **Use case**: Find similar/edited versions of the same image.

### Face Detection
- **Face Count**: Number of faces found in image
- **Location**: Bounding box coordinates (top, right, bottom, left)
- **Size**: Face dimensions in pixels
- **Encoding**: 128-dimensional face feature vector
- **Encoding Hash**: Unique identifier for the face encoding
- **Use case**: Track individuals across multiple photos.

### Face Comparison Distance
- **Distance < 0.5**: Very likely same person (strict)
- **Distance 0.5-0.6**: Probably same person (default)
- **Distance 0.6-0.7**: Possibly same person (lenient)
- **Distance > 0.7**: Likely different people

## Example Workflow

### 1. Analyze a Target Image
```bash
python3 socialscore.py target.jpg --json > target.json
```

### 2. Extract Face Encodings
The JSON output contains face encodings you can use for searching.

### 3. Compare Against Other Images
```bash
# Check if same person appears in another photo
python3 compare_faces.py target.jpg suspect.jpg
```

### 4. Search for Similar Images
Use perceptual hashes to find edited/resized versions:
- Compare phash values between images
- Low Hamming distance = similar images

## Use Cases

### Private Investigation
- Track individuals across social media photos
- Verify if photos are of the same person
- Find edited/manipulated versions of images

### Law Enforcement
- Match suspects across surveillance footage
- Correlate evidence from multiple sources
- Identify fake/doctored images

### Security & Fraud Detection
- Verify identity documents
- Detect deepfakes and manipulated images
- Cross-reference profiles across platforms

## Technical Details

### Face Recognition Algorithm
- Uses dlib's state-of-the-art face recognition
- 99.38% accuracy on Labeled Faces in the Wild benchmark
- Generates 128-dimensional face encodings
- Compares encodings using Euclidean distance

### Perceptual Hashing
- Resistant to minor image modifications
- Can detect cropping, resizing, compression
- Each hash type has different strengths:
  - Use phash for general similarity
  - Use dhash for gradient-preserved edits
  - Use whash for complex transformations

## Limitations

- Face recognition works best with:
  - Front-facing photos
  - Good lighting
  - Unobstructed faces
  - High resolution

- Will not work well with:
  - Extreme angles
  - Heavy makeup/disguises
  - Very low resolution
  - Severely occluded faces

## Privacy & Ethics

This tool is designed for legitimate investigative purposes by authorized professionals. Users must:
- Comply with all applicable laws and regulations
- Respect privacy rights
- Obtain necessary permissions/warrants
- Use responsibly and ethically

## Next Steps

Future enhancements could include:
- Reverse image search API integration (Google Vision, TinEye)
- Database for storing and searching face encodings
- Batch processing for multiple images
- Geographic/location filtering
- Timeline reconstruction
- Report generation

## Review saved posts locally

Use Python 3.8+ with no extra packages. Keep real cases outside this repository.
Copy the example once and replace its fictional rows with your records.

```sh
mkdir -p "$HOME/socialscore-case"
cp -n posts.example.csv "$HOME/socialscore-case/posts.csv"
```

Save as UTF-8 CSV. Each row represents one observation. Include the direct
HTTP(S) post URL in `url`. Optional columns are the exact `quote`, the time
you saved it (`captured_at`, e.g. `2026-01-02T03:04:00-05:00`), your
`reason` for disputing it, and an `attachment` filename for a saved copy.
Keep the originals. Repeated URLs remain separate so you can record edits.

```sh
python3 posts.py ~/socialscore-case/posts.csv -q "Jules" -q "@jules" --json
python3 posts.py ~/socialscore-case/posts.csv -q "example.org/" -o ~/socialscore-case/draft.txt
```

Search matches any supplied substring in the quote or URL, ignoring case.
Omit queries to see every row. Each populated field counts for 20% of
that row's completeness. The percentage measures record keeping only.
The tool does not verify claims, inspect files, fetch links or send reports.
Review each match, remove the private checklist, redact unrelated information,
and attach relevant evidence separately before submitting to each platform.
Use a new output filename for each draft. Existing files are protected.

## Discover links, preserve screenshots and export requests

Only `--discover` contacts a search provider. The provider receives the query.
Use a public phrase you are comfortable sharing. Local CSV files and screenshots
are never uploaded. The following examples use the case directory created above.

```sh
python3 posts.py --discover hn -q "example phrase" -o ~/socialscore-case/hn.csv
python3 posts.py --discover brave -q 'site:reddit.com "example phrase"' -o ~/socialscore-case/web.csv
```

The first command searches Hacker News through [Algolia](https://hn.algolia.com/api).
For indexed web pages, configure `BRAVE_SEARCH_API_KEY` in your environment
using your [Brave Search API](https://api-dashboard.search.brave.com/documentation/services/web-search)
account. Your plan may charge for queries. Change the site filter to target
other domains. Each call requests one page of 10 results by default
(`--limit 1` through `--limit 20`). Coverage is incomplete, particularly for
private, deleted or login-only posts. An API error stops the command.
A successful empty result produces a header-only CSV.

1. Review the returned links manually. Keep relevant rows, record the exact
   quote, capture time with time zone and your reason for disputing it.
   Search results alone don't establish who a post refers to.
2. Take a screenshot showing context. Preserve the original PNG or JPEG with
   the command below. Paste the printed filename into the row's `attachment`
   column. Repeat for additional screenshots on separate rows.

```sh
python3 posts.py --archive ~/Downloads/capture.png -o ~/socialscore-case/images
python3 posts.py ~/socialscore-case/web.csv --verify ~/socialscore-case/images
python3 posts.py ~/socialscore-case/web.csv --json
python3 posts.py ~/socialscore-case/web.csv --drafts ~/socialscore-case/requests
```

The archive stores unchanged bytes under their SHA-256 digest. Matching files
reuse one copy. Verification checks nonempty attachment references against the
filenames. It cannot establish when the image was captured or authenticate its
contents. Keep a separate backup of your original files and CSV.

Discovery collapses identical URLs within one response. Local review flags
repeated links with the same quote, ignoring scheme and a leading www.
Query strings and fragments count, so tracking parameters can hide duplicates.
`duplicate_of` refers to the first matching row in the filtered results,
starting at 1. All observations remain available.

The export directory must be new. Each row with a quote and reason gets a
separate text draft, including possible duplicates. Check `private.json` for
duplicates, skipped count, attachment references and platform instructions.
Guides are included for Reddit, Bluesky, X and Instagram. Other hosts receive
basic guidance. Keep the checklist private. Check each draft against the
original, remove sensitive URL parameters, and submit only relevant requests
manually. No screenshots are embedded or attached automatically.
