#!/usr/bin/env python3
"""
Dating Profile Verification Tool
Verify if profile photos match in-person photos to detect catfishing
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

try:
    import face_recognition
except ImportError:
    face_recognition = None

try:
    from deepface import DeepFace
except ImportError:
    DeepFace = None


def verify_profile(profile_photos: List[Path], verification_photo: Path, tolerance: float = 0.6) -> Dict[str, Any]:
    """
    Verify if verification photo matches any profile photos.
    
    Args:
        profile_photos: List of paths to profile photos
        verification_photo: Path to the real person's photo
        tolerance: Face matching tolerance
    
    Returns:
        Verification results with detailed analysis
    """
    results = {
        'profile_photos': [str(p) for p in profile_photos],
        'verification_photo': str(verification_photo),
        'tolerance': tolerance,
        'verified': False,
        'matches': [],
        'concerns': []
    }

    if face_recognition is None:
        results['error'] = (
            'face-recognition is not installed. '
            'Run: pip install -r requirements.txt'
        )
        return results

    if not profile_photos:
        results['error'] = 'At least one profile photo is required'
        return results
    
    try:
        # Load verification photo and get face encoding
        verif_image = face_recognition.load_image_file(str(verification_photo))
        verif_encodings = face_recognition.face_encodings(verif_image)
        
        if len(verif_encodings) == 0:
            results['error'] = 'No face detected in verification photo'
            return results
        
        verif_encoding = verif_encodings[0]  # Use first face
        
        # Get demographics from verification photo
        if DeepFace is not None:
            try:
                verif_demo = DeepFace.analyze(
                    img_path=str(verification_photo),
                    actions=['age', 'gender', 'race'],
                    enforce_detection=False,
                    detector_backend='opencv'
                )
                if isinstance(verif_demo, list):
                    verif_demo = verif_demo[0]

                results['verification_demographics'] = {
                    'age': verif_demo.get('age'),
                    'gender': verif_demo.get('dominant_gender'),
                    'race': verif_demo.get('dominant_race')
                }
            except Exception:
                results['verification_demographics'] = None
        else:
            results['verification_demographics'] = None
        
        # Check each profile photo
        matches_found = []
        for idx, profile_path in enumerate(profile_photos):
            profile_result = {
                'photo_index': idx,
                'photo_path': str(profile_path),
                'face_match': False,
                'distance': None
            }
            
            try:
                # Face matching
                profile_image = face_recognition.load_image_file(str(profile_path))
                profile_encodings = face_recognition.face_encodings(profile_image)
                
                if len(profile_encodings) == 0:
                    profile_result['error'] = 'No face detected'
                else:
                    # Compare with first face in profile
                    distance = face_recognition.face_distance([verif_encoding], profile_encodings[0])[0]
                    profile_result['distance'] = float(distance)
                    profile_result['face_match'] = distance <= tolerance
                    
                    if profile_result['face_match']:
                        matches_found.append(profile_result)
                
                # Get demographics
                if DeepFace is not None:
                    try:
                        profile_demo = DeepFace.analyze(
                            img_path=str(profile_path),
                            actions=['age', 'gender', 'race'],
                            enforce_detection=False,
                            detector_backend='opencv'
                        )
                        if isinstance(profile_demo, list):
                            profile_demo = profile_demo[0]

                        profile_result['demographics'] = {
                            'age': profile_demo.get('age'),
                            'gender': profile_demo.get('dominant_gender'),
                            'race': profile_demo.get('dominant_race')
                        }

                        # Check for demographic discrepancies when both estimates
                        # are present. DeepFace can legitimately return null values.
                        if results['verification_demographics']:
                            verif_age = results['verification_demographics']['age']
                            profile_age = profile_result['demographics']['age']
                            if verif_age is not None and profile_age is not None:
                                age_diff = abs(verif_age - profile_age)

                                if age_diff > 10:
                                    results['concerns'].append(
                                        f"Photo {idx}: Significant age difference ({age_diff} years)"
                                    )

                            verification_gender = results['verification_demographics']['gender']
                            profile_gender = profile_result['demographics']['gender']
                            if (
                                verification_gender is not None
                                and profile_gender is not None
                                and verification_gender != profile_gender
                            ):
                                results['concerns'].append(
                                    f"Photo {idx}: Gender mismatch"
                                )

                    except Exception:
                        profile_result['demographics'] = None
                else:
                    profile_result['demographics'] = None
                
            except Exception as e:
                profile_result['error'] = str(e)
            
            results['matches'].append(profile_result)
        
        # Overall verdict
        results['verified'] = len(matches_found) > 0
        results['match_count'] = len(matches_found)
        results['match_percentage'] = (len(matches_found) / len(profile_photos)) * 100
        
        if not results['verified']:
            results['concerns'].append("⚠️  CATFISH ALERT: No profile photos match verification photo")
        elif results['match_percentage'] < 50:
            results['concerns'].append(f"⚠️  WARNING: Only {results['match_percentage']:.0f}% of profile photos match")
        
        return results
        
    except Exception as e:
        results['error'] = str(e)
        return results


def main():
    parser = argparse.ArgumentParser(
        description='Verify dating profile photos against real person photo',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Verify one profile photo
  %(prog)s --profile profile1.jpg --verify real_person.jpg
  
  # Verify multiple profile photos
  %(prog)s --profile photo1.jpg photo2.jpg photo3.jpg --verify real_person.jpg
  
  # Strict matching
  %(prog)s --profile photo1.jpg --verify real_person.jpg --strict
  
  # JSON output
  %(prog)s --profile photo1.jpg --verify real_person.jpg --json
        """
    )
    
    parser.add_argument('--profile', nargs='+', required=True,
                       help='Profile photo(s) to verify')
    parser.add_argument('--verify', required=True,
                       help='Photo of the real person (verification photo)')
    parser.add_argument('--tolerance', type=float, default=0.6,
                       help='Face matching tolerance (default: 0.6)')
    parser.add_argument('--strict', action='store_true',
                       help='Use strict matching (tolerance=0.5)')
    parser.add_argument('--lenient', action='store_true',
                       help='Use lenient matching (tolerance=0.7)')
    parser.add_argument('--json', action='store_true',
                       help='Output results as JSON')
    
    args = parser.parse_args()
    
    # Validate paths
    profile_photos = [Path(p) for p in args.profile]
    verification_photo = Path(args.verify)
    
    for path in profile_photos + [verification_photo]:
        if not path.exists():
            print(f"Error: File not found: {path}", file=sys.stderr)
            sys.exit(1)
    
    # Set tolerance
    tolerance = args.tolerance
    if args.strict:
        tolerance = 0.5
    elif args.lenient:
        tolerance = 0.7
    
    # Run verification
    results = verify_profile(profile_photos, verification_photo, tolerance)
    
    # Output results
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print("=" * 80)
        print("DATING PROFILE VERIFICATION")
        print("=" * 80)
        print(f"Verification Photo: {results['verification_photo']}")
        print(f"Profile Photos: {len(profile_photos)}")
        print(f"Tolerance: {results['tolerance']}")
        print()
        
        if 'error' in results:
            print(f"❌ Error: {results['error']}")
            sys.exit(1)
        
        # Verification demographics
        if results.get('verification_demographics'):
            demo = results['verification_demographics']
            print("--- VERIFICATION PHOTO ANALYSIS ---")
            print(f"Estimated Age: {demo['age']} years")
            print(f"Gender: {demo['gender']}")
            print(f"Race/Ethnicity: {demo['race']}")
            print()
        
        # Match results
        print("--- PROFILE PHOTO ANALYSIS ---")
        for match in results['matches']:
            status = "✓ MATCH" if match.get('face_match') else "✗ NO MATCH"
            print(f"\nPhoto {match['photo_index']}: {match['photo_path']}")
            print(f"  Status: {status}")
            
            if match.get('distance') is not None:
                print(f"  Face Distance: {match['distance']:.4f}")
                confidence = max(0.0, min(1.0, 1 - match['distance']))
                print(f"  Confidence: {confidence:.2%}")
            
            if match.get('demographics'):
                demo = match['demographics']
                print(f"  Age: {demo['age']} years")
                print(f"  Gender: {demo['gender']}")
                print(f"  Race/Ethnicity: {demo['race']}")
            
            if match.get('error'):
                print(f"  Error: {match['error']}")
        
        print()
        print("=" * 80)
        print(f"MATCHES: {results['match_count']}/{len(profile_photos)} ({results['match_percentage']:.0f}%)")
        print()
        
        if results['verified']:
            print("✅ VERIFIED: Profile photos match verification photo")
        else:
            print("❌ NOT VERIFIED: Profile photos do NOT match verification photo")
        
        if results['concerns']:
            print("\n⚠️  CONCERNS:")
            for concern in results['concerns']:
                print(f"  • {concern}")
        
        print("=" * 80)
        
        # Exit code based on verification
        sys.exit(0 if results['verified'] else 1)


if __name__ == '__main__':
    main()
