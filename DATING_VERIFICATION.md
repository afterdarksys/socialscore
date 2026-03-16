# Dating Profile Verification - Anti-Catfishing Tool

## The Problem
You went on a date and the person looked **completely different** from their profile photos. Maybe they used someone else's photos entirely (catfishing), or used heavily edited/old photos with significantly different age, weight, etc.

## The Solution
SocialScore can verify if profile photos match the real person by:
1. **Face Matching** - Detect if it's literally a different person
2. **Age Estimation** - Catch profiles lying about age by 10+ years
3. **Demographic Analysis** - Identify inconsistencies in gender, ethnicity
4. **Photo Metadata** - Extract GPS coordinates, timestamps, camera info

## Quick Start

### Installation
```bash
# Install all dependencies (this may take a few minutes)
pip3 install -r requirements.txt

# On macOS, you may need cmake first:
brew install cmake
```

### Use Case 1: Verify Before the Date

Save their profile photos and run verification if you have a reference photo:

```bash
# Compare their profile photo with a known photo of them
python3 verify_dating_profile.py \
  --profile their_profile1.jpg their_profile2.jpg \
  --verify reference_photo.jpg
```

### Use Case 2: Verify After the Date

Take a photo during the date (or get from social media) and compare to their profile:

```bash
# Compare profile photos with the real person you met
python3 verify_dating_profile.py \
  --profile dating_app_photo1.jpg dating_app_photo2.jpg \
  --verify person_i_met.jpg
```

**Expected Output:**
```
✅ VERIFIED: Profile photos match verification photo
```
or
```
❌ NOT VERIFIED: Profile photos do NOT match verification photo
⚠️  CATFISH ALERT: No profile photos match verification photo
```

### Use Case 3: Age Verification

Check if their profile age matches their actual appearance:

```bash
# Estimate age from their photos
python3 socialscore.py their_photo.jpg --guess-age

# Full demographic analysis
python3 socialscore.py their_photo.jpg --demographics
```

**Output includes:**
- Estimated age (e.g., "27 years old")
- Gender confidence
- Emotion analysis
- Face location data

### Use Case 4: Reverse Image Search Prep

Extract perceptual hashes to search for stolen photos:

```bash
# Get image fingerprints
python3 socialscore.py their_photo.jpg --json > analysis.json
```

Use the `perceptual_hashes` from the JSON to:
- Search Google Images
- Check TinEye
- Compare against database of known catfish photos

## Real World Examples

### Example 1: Complete Catfish
**Scenario:** Profile showed a model, met someone completely different

```bash
python3 verify_dating_profile.py \
  --profile model_photo.jpg \
  --verify person_i_met.jpg
```

**Result:**
```
❌ NOT VERIFIED
Face Distance: 0.89 (very different)
⚠️  CATFISH ALERT: No profile photos match verification photo
```

### Example 2: Age Deception
**Scenario:** Profile said 28, looked 45

```bash
python3 socialscore.py profile_photo.jpg --guess-age
```

**Result:**
```
Age: 43 years old
⚠️  Profile claims: 28
⚠️  Discrepancy: 15 years
```

### Example 3: Gender Deception
**Scenario:** Unexpected gender mismatch

```bash
python3 socialscore.py profile_photo.jpg --demographics
```

**Result:**
```
Gender: Man
  Man: 98.5%
  Woman: 1.5%
```

### Example 4: Stolen Photos
**Scenario:** Photos are from someone's Instagram/social media

```bash
# Extract perceptual hashes
python3 socialscore.py suspicious_photo.jpg

# Compare with original photo
python3 compare_faces.py suspicious_photo.jpg original_instagram_photo.jpg
```

## For Dating App Integration

If you're building this into a dating service:

### 1. Profile Verification Badge
```python
# Verify user's selfie matches their profile photos
result = verify_profile(
    profile_photos=['photo1.jpg', 'photo2.jpg'],
    verification_photo='selfie_with_id.jpg',
    tolerance=0.5  # Strict
)

if result['verified'] and result['match_percentage'] >= 80:
    award_verified_badge(user)
```

### 2. Age Verification
```python
# Check profile age matches photo age
demographics = analyze_demographics('profile_photo.jpg')
estimated_age = demographics['faces'][0]['age']
profile_age = user.profile_age

if abs(estimated_age - profile_age) > 5:
    flag_for_review(user, f"Age discrepancy: {abs(estimated_age - profile_age)} years")
```

### 3. Reverse Image Search
```python
# Check if photos are stolen from internet
perceptual_hashes = calculate_perceptual_hashes('profile_photo.jpg')
if photo_exists_in_database(perceptual_hashes['phash']):
    flag_for_review(user, "Possible stolen photo")
```

### 4. Live Verification
```python
# During video chat, capture frame and verify
live_frame = capture_video_frame()
result = compare_faces(
    'profile_photo.jpg',
    live_frame,
    tolerance=0.6
)

if not result['any_match']:
    report_catfish(user)
```

## API for Dating Service

### Endpoint: Verify Profile
```bash
POST /api/verify-profile
{
  "profile_photos": ["url1", "url2"],
  "verification_photo": "url3",
  "tolerance": 0.6
}

Response:
{
  "verified": true,
  "match_percentage": 85.5,
  "concerns": [],
  "age_estimate": 28,
  "demographics": {...}
}
```

### Endpoint: Analyze Photo
```bash
POST /api/analyze-photo
{
  "photo_url": "url",
  "features": ["age", "gender", "race", "faces"]
}

Response:
{
  "face_count": 1,
  "age": 27,
  "gender": "Woman",
  "confidence": 0.95
}
```

## Privacy & Legal Considerations

### For Users
- Only use on photos you have permission to analyze
- Don't share results publicly
- Use for personal safety/verification only

### For Dating Services
- Obtain user consent for verification
- Store biometric data securely (encrypted)
- Comply with GDPR/CCPA/BIPA
- Allow users to opt-out
- Disclose use of AI age/demographic estimation
- Don't discriminate based on demographics

### Ethical Use
✅ **Good:**
- Verifying someone is who they claim to be
- Protecting users from catfishing/scams
- Age verification for legal compliance

❌ **Bad:**
- Discriminating based on race/ethnicity
- Rejecting users based on AI age estimates
- Sharing verification data with third parties
- Using without explicit consent

## Technical Notes

### Accuracy
- **Face Matching**: ~99% accurate with good quality photos
- **Age Estimation**: ±5-7 years typical error
- **Gender**: ~95% accurate
- **Race/Ethnicity**: ~85% accurate, but sensitive - use carefully

### Best Results
- Use high-resolution photos (>500px)
- Front-facing photos with good lighting
- Unobstructed face
- Multiple photos for better confidence

### Limitations
- Heavy makeup can affect results
- Filters/photo editing reduces accuracy
- Age estimates are approximations
- Works poorly with extreme angles
- Sunglasses/masks block face detection

## Next Steps

1. **Test with real photos** - Try the verification tool
2. **Integrate into dating app** - Add verification flow
3. **Build photo database** - Store face encodings for quick lookup
4. **Add reverse image search** - Integrate Google Vision or TinEye API
5. **Create reporting system** - Let users report suspected catfish profiles

## Support

For issues or questions:
- Check USAGE.md for detailed documentation
- Review example scripts in this directory
- Test with `--help` flag on any script

## Remember

This tool is designed to protect people from deception and fraud. The goal is **safety and transparency** in dating, not discrimination or invasion of privacy. Use responsibly!
