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
