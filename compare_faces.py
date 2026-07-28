#!/usr/bin/env python3
"""
Face comparison utility for SocialScore
Compares faces between two images to determine if they're the same person
"""

import argparse
import sys
from pathlib import Path

try:
    import face_recognition
except ImportError:
    face_recognition = None


def compare_faces(image1_path: Path, image2_path: Path, tolerance: float = 0.6):
    """
    Compare faces in two images.
    
    Args:
        image1_path: Path to first image
        image2_path: Path to second image
        tolerance: How much distance between faces to consider a match (lower = stricter)
    
    Returns:
        Dictionary with comparison results
    """
    results = {
        'image1': str(image1_path),
        'image2': str(image2_path),
        'tolerance': tolerance
    }

    if face_recognition is None:
        results['error'] = (
            'face-recognition is not installed. '
            'Run: pip install -r requirements.txt'
        )
        return results
    
    try:
        # Load images
        image1 = face_recognition.load_image_file(str(image1_path))
        image2 = face_recognition.load_image_file(str(image2_path))
        
        # Get face encodings
        encodings1 = face_recognition.face_encodings(image1)
        encodings2 = face_recognition.face_encodings(image2)
        
        results['faces_in_image1'] = len(encodings1)
        results['faces_in_image2'] = len(encodings2)
        
        if len(encodings1) == 0:
            results['error'] = 'No faces found in first image'
            return results
        
        if len(encodings2) == 0:
            results['error'] = 'No faces found in second image'
            return results
        
        # Compare each face in image1 with each face in image2
        matches = []
        for i, enc1 in enumerate(encodings1):
            for j, enc2 in enumerate(encodings2):
                # Calculate face distance (lower = more similar)
                distance = face_recognition.face_distance([enc1], enc2)[0]
                is_match = distance <= tolerance
                
                matches.append({
                    'face1_id': i,
                    'face2_id': j,
                    'distance': float(distance),
                    'is_match': bool(is_match),
                    # This is a display-oriented similarity, not a calibrated
                    # probability. Keep it within a meaningful percentage range.
                    'confidence': float(max(0.0, min(1.0, 1 - distance)))
                })
        
        results['matches'] = matches
        results['any_match'] = any(m['is_match'] for m in matches)
        
        return results
        
    except Exception as e:
        results['error'] = str(e)
        return results


def main():
    parser = argparse.ArgumentParser(
        description='Compare faces between two images',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s photo1.jpg photo2.jpg
  %(prog)s photo1.jpg photo2.jpg --tolerance 0.5
  %(prog)s photo1.jpg photo2.jpg --strict
        """
    )
    
    parser.add_argument('image1', type=str, help='Path to first image')
    parser.add_argument('image2', type=str, help='Path to second image')
    parser.add_argument('--tolerance', type=float, default=0.6,
                       help='Distance threshold for matching (default: 0.6, lower = stricter)')
    parser.add_argument('--strict', action='store_true',
                       help='Use strict matching (tolerance=0.5)')
    parser.add_argument('--lenient', action='store_true',
                       help='Use lenient matching (tolerance=0.7)')
    
    args = parser.parse_args()
    
    # Validate paths
    image1_path = Path(args.image1)
    image2_path = Path(args.image2)
    
    for path in [image1_path, image2_path]:
        if not path.exists():
            print(f"Error: File not found: {path}", file=sys.stderr)
            sys.exit(1)
    
    # Set tolerance
    tolerance = args.tolerance
    if args.strict:
        tolerance = 0.5
    elif args.lenient:
        tolerance = 0.7
    
    # Compare faces
    results = compare_faces(image1_path, image2_path, tolerance)
    
    # Print results
    print("=" * 80)
    print("FACE COMPARISON RESULTS")
    print("=" * 80)
    print(f"Image 1: {results['image1']}")
    print(f"Image 2: {results['image2']}")
    print(f"Tolerance: {results['tolerance']}")
    print()
    
    if 'error' in results:
        print(f"Error: {results['error']}")
        sys.exit(1)
    
    print(f"Faces in Image 1: {results['faces_in_image1']}")
    print(f"Faces in Image 2: {results['faces_in_image2']}")
    print()
    
    print("--- COMPARISON DETAILS ---")
    for match in results['matches']:
        status = "✓ MATCH" if match['is_match'] else "✗ NO MATCH"
        print(f"Face {match['face1_id']} vs Face {match['face2_id']}: {status}")
        print(f"  Distance: {match['distance']:.4f}")
        print(f"  Confidence: {match['confidence']:.2%}")
        print()
    
    print("=" * 80)
    if results['any_match']:
        print("RESULT: SAME PERSON DETECTED")
    else:
        print("RESULT: DIFFERENT PEOPLE")
    print("=" * 80)


if __name__ == '__main__':
    main()
