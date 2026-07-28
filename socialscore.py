#!/usr/bin/env python3
"""
SocialScore - Image metadata and hash extraction tool
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Dict, Any, List
import numpy as np
from PIL import Image
from PIL.ExifTags import TAGS

try:
    import cv2
except ImportError:
    cv2 = None

try:
    import face_recognition
except ImportError:
    face_recognition = None

try:
    import imagehash
except ImportError:
    imagehash = None

try:
    from deepface import DeepFace
except ImportError:
    DeepFace = None


def calculate_hashes(image_path: Path) -> Dict[str, str]:
    """Calculate multiple cryptographic hashes for an image file."""
    hashes = {}
    
    with open(image_path, 'rb') as f:
        data = f.read()
        
    hashes['md5'] = hashlib.md5(data).hexdigest()
    hashes['sha1'] = hashlib.sha1(data).hexdigest()
    hashes['sha256'] = hashlib.sha256(data).hexdigest()
    hashes['sha512'] = hashlib.sha512(data).hexdigest()
    
    return hashes


def extract_exif(image_path: Path) -> Dict[str, Any]:
    """Extract EXIF metadata from an image."""
    try:
        with Image.open(image_path) as image:
            exif_data = {}

            exif = image.getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = TAGS.get(tag_id, tag_id)
                    # Convert bytes to string for JSON serialization
                    if isinstance(value, bytes):
                        try:
                            value = value.decode('utf-8', errors='ignore')
                        except UnicodeError:
                            value = str(value)
                    exif_data[tag] = value
        
        return exif_data
    except Exception as e:
        return {'error': str(e)}


def get_image_info(image_path: Path) -> Dict[str, Any]:
    """Get comprehensive information about an image."""
    try:
        with Image.open(image_path) as image:
            return {
                'format': image.format,
                'mode': image.mode,
                'size': {'width': image.width, 'height': image.height},
                'file_size_bytes': image_path.stat().st_size
            }
    except Exception as e:
        return {'error': str(e)}


def calculate_perceptual_hashes(image_path: Path) -> Dict[str, str]:
    """Calculate perceptual hashes for image similarity detection."""
    if imagehash is None:
        return {'error': 'ImageHash is not installed'}
    
    try:
        with Image.open(image_path) as image:
            return {
                'ahash': str(imagehash.average_hash(image)),
                'phash': str(imagehash.phash(image)),
                'dhash': str(imagehash.dhash(image)),
                'whash': str(imagehash.whash(image)),
                'colorhash': str(imagehash.colorhash(image))
            }
    except Exception as e:
        return {'error': str(e)}


def detect_faces(image_path: Path) -> Dict[str, Any]:
    """Detect faces in the image and extract encodings."""
    if face_recognition is None:
        return {'error': 'face-recognition is not installed'}
    
    try:
        # Load image
        image = face_recognition.load_image_file(str(image_path))
        
        # Find face locations and encodings
        face_locations = face_recognition.face_locations(image)
        face_encodings = face_recognition.face_encodings(image, face_locations)
        
        faces = []
        for idx, (location, encoding) in enumerate(zip(face_locations, face_encodings)):
            top, right, bottom, left = location
            faces.append({
                'face_id': idx,
                'location': {
                    'top': int(top),
                    'right': int(right),
                    'bottom': int(bottom),
                    'left': int(left),
                    'width': int(right - left),
                    'height': int(bottom - top)
                },
                # Convert encoding to list for JSON serialization
                'encoding': encoding.tolist(),
                'encoding_hash': hashlib.sha256(encoding.tobytes()).hexdigest()
            })
        
        return {
            'face_count': len(faces),
            'faces': faces
        }
    except Exception as e:
        return {'error': str(e)}


def detect_objects(image_path: Path) -> Dict[str, Any]:
    """Detect objects using OpenCV's pre-trained models."""
    if cv2 is None:
        return {'error': 'opencv-python is not installed'}
    
    try:
        # Load image with OpenCV
        image = cv2.imread(str(image_path))
        if image is None:
            return {'error': 'Could not load image with OpenCV'}
        
        # Get image properties
        height, width, channels = image.shape
        
        # Calculate color histogram
        hist_b = cv2.calcHist([image], [0], None, [256], [0, 256])
        hist_g = cv2.calcHist([image], [1], None, [256], [0, 256])
        hist_r = cv2.calcHist([image], [2], None, [256], [0, 256])
        
        # Calculate dominant colors
        pixels = image.reshape(-1, 3)
        pixels = np.float32(pixels)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        k = 5  # Number of dominant colors
        _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        
        # Convert to regular Python types
        dominant_colors = [
            {
                'rgb': [int(c) for c in color],
                'hex': '#{:02x}{:02x}{:02x}'.format(int(color[2]), int(color[1]), int(color[0]))
            }
            for color in centers
        ]
        
        return {
            'dimensions': {'width': int(width), 'height': int(height), 'channels': int(channels)},
            'dominant_colors': dominant_colors,
            'color_space': 'BGR'
        }
    except Exception as e:
        return {'error': str(e)}


def analyze_demographics(image_path: Path) -> Dict[str, Any]:
    """Experimental: Analyze age, gender, race, and emotion using DeepFace."""
    if DeepFace is None:
        return {'error': 'DeepFace not available. Install: pip install deepface tensorflow'}
    
    try:
        # Analyze image with DeepFace
        # This will download models on first run
        analysis = DeepFace.analyze(
            img_path=str(image_path),
            actions=['age', 'gender', 'race', 'emotion'],
            enforce_detection=False,  # Don't fail if no face detected
            detector_backend='opencv'
        )
        
        # Handle both single face and multiple faces
        if isinstance(analysis, list):
            faces = []
            for idx, face_data in enumerate(analysis):
                faces.append({
                    'face_id': idx,
                    'age': face_data.get('age'),
                    'gender': {
                        'prediction': face_data.get('dominant_gender'),
                        'confidence': face_data.get('gender', {})
                    },
                    'race': {
                        'prediction': face_data.get('dominant_race'),
                        'probabilities': face_data.get('race', {})
                    },
                    'emotion': {
                        'prediction': face_data.get('dominant_emotion'),
                        'probabilities': face_data.get('emotion', {})
                    },
                    'region': face_data.get('region', {})
                })
            return {
                'face_count': len(faces),
                'faces': faces,
                'disclaimer': 'EXPERIMENTAL: Results are AI estimates and may be inaccurate'
            }
        else:
            # Single face result
            return {
                'face_count': 1,
                'faces': [{
                    'face_id': 0,
                    'age': analysis.get('age'),
                    'gender': {
                        'prediction': analysis.get('dominant_gender'),
                        'confidence': analysis.get('gender', {})
                    },
                    'race': {
                        'prediction': analysis.get('dominant_race'),
                        'probabilities': analysis.get('race', {})
                    },
                    'emotion': {
                        'prediction': analysis.get('dominant_emotion'),
                        'probabilities': analysis.get('emotion', {})
                    },
                    'region': analysis.get('region', {})
                }],
                'disclaimer': 'EXPERIMENTAL: Results are AI estimates and may be inaccurate'
            }
    except Exception as e:
        return {'error': str(e)}


def analyze_image(image_path: Path, enable_cv: bool = True, enable_demographics: bool = False) -> Dict[str, Any]:
    """Perform complete analysis of an image file."""
    result = {
        'file_path': str(image_path),
        'file_name': image_path.name,
        'hashes': calculate_hashes(image_path),
        'image_info': get_image_info(image_path),
        'exif_data': extract_exif(image_path)
    }
    
    # Each CV feature has independent dependencies. Run every available feature
    # instead of disabling the whole analysis when one optional package is absent.
    if enable_cv:
        result['perceptual_hashes'] = calculate_perceptual_hashes(image_path)
        result['face_detection'] = detect_faces(image_path)
        result['cv_analysis'] = detect_objects(image_path)

        unavailable = []
        if imagehash is None:
            unavailable.append('ImageHash')
        if face_recognition is None:
            unavailable.append('face-recognition')
        if cv2 is None:
            unavailable.append('opencv-python')
        if unavailable:
            result['cv_note'] = (
                f"Some CV features are unavailable ({', '.join(unavailable)}). "
                "Run: pip install -r requirements.txt"
            )
    
    # Add experimental demographics analysis
    if enable_demographics:
        result['demographics'] = analyze_demographics(image_path)
    
    return result


def format_human_readable(data: Dict[str, Any]) -> str:
    """Format analysis results for human-readable output."""
    output = []
    output.append("=" * 80)
    output.append(f"SOCIALSCORE ANALYSIS: {data['file_name']}")
    output.append("=" * 80)
    output.append(f"\nFile: {data['file_path']}")
    
    # Image Info
    output.append("\n--- IMAGE INFORMATION ---")
    info = data['image_info']
    if 'error' not in info:
        output.append(f"Format: {info.get('format', 'N/A')}")
        output.append(f"Mode: {info.get('mode', 'N/A')}")
        output.append(f"Dimensions: {info['size']['width']}x{info['size']['height']}")
        output.append(f"File Size: {info['file_size_bytes']:,} bytes")
    else:
        output.append(f"Error: {info['error']}")
    
    # Hashes
    output.append("\n--- CRYPTOGRAPHIC HASHES ---")
    for hash_type, hash_value in data['hashes'].items():
        output.append(f"{hash_type.upper()}: {hash_value}")
    
    # EXIF Data
    output.append("\n--- EXIF METADATA ---")
    exif = data['exif_data']
    if exif and 'error' not in exif:
        for key, value in exif.items():
            # Truncate very long values
            value_str = str(value)
            if len(value_str) > 100:
                value_str = value_str[:97] + "..."
            output.append(f"{key}: {value_str}")
    elif 'error' in exif:
        output.append(f"Error: {exif['error']}")
    else:
        output.append("No EXIF data found")
    
    # Perceptual Hashes
    if 'perceptual_hashes' in data:
        output.append("\n--- PERCEPTUAL HASHES (for similarity matching) ---")
        phashes = data['perceptual_hashes']
        if 'error' not in phashes:
            for hash_type, hash_value in phashes.items():
                output.append(f"{hash_type.upper()}: {hash_value}")
        else:
            output.append(f"Error: {phashes['error']}")
    
    # Face Detection
    if 'face_detection' in data:
        output.append("\n--- FACE DETECTION ---")
        faces = data['face_detection']
        if 'error' not in faces:
            output.append(f"Faces Found: {faces['face_count']}")
            if faces['face_count'] > 0:
                for face in faces['faces']:
                    loc = face['location']
                    output.append(f"  Face #{face['face_id']}: ")
                    output.append(f"    Location: ({loc['left']}, {loc['top']}) to ({loc['right']}, {loc['bottom']})")
                    output.append(f"    Size: {loc['width']}x{loc['height']} pixels")
                    output.append(f"    Encoding Hash: {face['encoding_hash']}")
        else:
            output.append(f"Error: {faces['error']}")
    
    # CV Analysis
    if 'cv_analysis' in data:
        output.append("\n--- COMPUTER VISION ANALYSIS ---")
        cv_data = data['cv_analysis']
        if 'error' not in cv_data:
            if 'dominant_colors' in cv_data:
                output.append(f"Dominant Colors:")
                for idx, color in enumerate(cv_data['dominant_colors'], 1):
                    output.append(f"  Color {idx}: {color['hex']} (RGB: {color['rgb']})")
        else:
            output.append(f"Error: {cv_data['error']}")
    
    # CV Note
    if 'cv_note' in data:
        output.append(f"\n--- NOTE ---")
        output.append(data['cv_note'])
    
    # Demographics (Experimental)
    if 'demographics' in data:
        output.append("\n--- DEMOGRAPHICS (EXPERIMENTAL) ---")
        demo = data['demographics']
        if 'error' not in demo:
            output.append(f"Faces Analyzed: {demo['face_count']}")
            if demo['face_count'] > 0:
                for face in demo['faces']:
                    output.append(f"\n  Face #{face['face_id']}:")
                    output.append(f"    Age: {face['age']} years old")
                    output.append(f"    Gender: {face['gender']['prediction']}")
                    if face['gender']['confidence']:
                        for gender, conf in face['gender']['confidence'].items():
                            output.append(f"      {gender}: {conf:.1f}%")
                    output.append(f"    Race/Ethnicity: {face['race']['prediction']}")
                    if face['race']['probabilities']:
                        sorted_races = sorted(face['race']['probabilities'].items(), 
                                            key=lambda x: x[1], reverse=True)
                        for race, prob in sorted_races[:3]:  # Top 3
                            output.append(f"      {race}: {prob:.1f}%")
                    output.append(f"    Emotion: {face['emotion']['prediction']}")
                    if face['emotion']['probabilities']:
                        sorted_emotions = sorted(face['emotion']['probabilities'].items(), 
                                               key=lambda x: x[1], reverse=True)
                        for emotion, prob in sorted_emotions[:3]:  # Top 3
                            output.append(f"      {emotion}: {prob:.1f}%")
            output.append(f"\n  ⚠️  {demo['disclaimer']}")
        else:
            output.append(f"Error: {demo['error']}")
    
    output.append("\n" + "=" * 80)
    return "\n".join(output)


def main():
    parser = argparse.ArgumentParser(
        description='SocialScore - Extract metadata and hashes from images',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s image.jpg
  %(prog)s image.jpg --json
  %(prog)s image.jpg --output report.json
        """
    )
    
    parser.add_argument('image', type=str, help='Path to image file')
    parser.add_argument('--json', action='store_true', 
                       help='Output results in JSON format')
    parser.add_argument('--output', '-o', type=str, metavar='FILE',
                       help='Write output to file instead of stdout')
    parser.add_argument('--no-cv', action='store_true',
                       help='Disable computer vision features (face detection, perceptual hashing)')
    parser.add_argument('--guess-age', action='store_true',
                       help='EXPERIMENTAL: Estimate age using AI (requires deepface)')
    parser.add_argument('--guess-nationality', action='store_true',
                       help='EXPERIMENTAL: Estimate race/ethnicity using AI (requires deepface)')
    parser.add_argument('--demographics', action='store_true',
                       help='EXPERIMENTAL: Full demographic analysis (age, gender, race, emotion)')
    
    args = parser.parse_args()
    
    # Validate image path
    image_path = Path(args.image)
    if not image_path.exists():
        print(f"Error: File not found: {image_path}", file=sys.stderr)
        sys.exit(1)
    
    if not image_path.is_file():
        print(f"Error: Not a file: {image_path}", file=sys.stderr)
        sys.exit(1)
    
    # Analyze image
    try:
        # Enable demographics if any demographic flag is set
        enable_demographics = args.demographics or args.guess_age or args.guess_nationality
        results = analyze_image(image_path, enable_cv=not args.no_cv, enable_demographics=enable_demographics)
        
        # Format output
        if args.json:
            output_text = json.dumps(results, indent=2)
        else:
            output_text = format_human_readable(results)
        
        # Write output
        if args.output:
            output_path = Path(args.output)
            output_path.write_text(output_text)
            print(f"Results written to: {output_path}")
        else:
            print(output_text)
            
    except Exception as e:
        print(f"Error analyzing image: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
