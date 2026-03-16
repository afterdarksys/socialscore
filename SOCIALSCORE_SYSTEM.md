# SocialScore - Global Social Reputation System

## Overview
SocialScore is a comprehensive system for calculating global social reputation scores based on a person's presence and behavior across social networks worldwide (US, EU, and Asia/HK).

## The Complete System

### 1. Face Recognition & Identity Matching
- Extract faces from photos
- Create unique face encodings (128-dimensional vectors)
- Match faces across different photos and platforms
- Detect catfishing and fake profiles

### 2. Social Network Crawling
- Search across 20+ platforms globally:
  - **US**: Facebook, Twitter, Instagram, LinkedIn, TikTok, Snapchat, Reddit, Pinterest, YouTube
  - **EU**: VK, Odnoklassniki, XING, Tuenti
  - **Asia/HK**: Weibo, WeChat, LINE, KakaoTalk, Douyin, Xiaohongshu, Bilibili
- Find all profiles belonging to the same person
- Track activity, posts, and interactions

### 3. Behavior Analysis
Track and score behaviors:

**Positive (+points):**
- Disability advocacy: +15 points
- Charity support: +10 points
- Community service: +20 points
- Helpful comments: +2 points
- Verified profiles: +25 points

**Negative (-points):**
- Catfishing: -100 points
- Hate speech: -100 points
- Scam attempts: -75 points
- Harassment: -50 points
- Misinformation: -30 points
- Online fights: -10 points

### 4. Score Calculation
- **Base score**: 500 (neutral)
- **Range**: 0-1000
- **Ratings**:
  - 900+: Exceptional
  - 800-899: Excellent
  - 700-799: Very Good
  - 600-699: Good
  - 500-599: Average
  - 400-499: Below Average
  - 300-399: Poor
  - 200-299: Very Poor
  - 0-199: Extremely Poor

### 5. Global Database
- SQLite database storing:
  - Person identities (linked by face encodings)
  - Social profiles (all platforms)
  - Behavior records (with evidence links)
  - Tags and metadata
- Fast queries by face, username, or platform
- Leaderboards (top/bottom scores)
- Flagged users (serious offenders)

## Use Cases

### Dating Apps
```python
# Verify profile before/after date
python3 verify_dating_profile.py \
  --profile dating_profile.jpg \
  --verify person_i_met.jpg

# Check their social score
python3 lookup_score.py --face dating_profile.jpg
```

### Background Checks
```python
# Find all social media profiles
python3 find_person.py --face photo.jpg --regions us eu hk

# Generate full report
python3 generate_report.py --person-id person_12345
```

### Fraud Prevention
```python
# Check if someone is a known scammer
python3 check_flags.py --username suspicious_user

# Verify identity across platforms
python3 verify_identity.py --platforms facebook twitter instagram
```

### Community Moderation
```python
# Check user reputation before granting access
score = get_social_score(user_photo)
if score < 400:
    flag_for_manual_review(user)
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   SocialScore System                     │
└─────────────────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────▼────┐      ┌──────▼──────┐   ┌──────▼──────┐
   │  Image  │      │   Social    │   │   Scoring   │
   │ Analysis│      │  Crawlers   │   │   Engine    │
   └────┬────┘      └──────┬──────┘   └──────┬──────┘
        │                  │                  │
        │ Face Encoding    │ Profile Data     │ Behaviors
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
                    ┌──────▼──────┐
                    │   Database  │
                    │   (SQLite)  │
                    └─────────────┘
```

## Components

### Core Files

1. **socialscore.py** - Image analysis
   - Extract metadata, hashes, EXIF
   - Face detection & recognition
   - Age/demographic estimation

2. **compare_faces.py** - Face matching
   - Compare two photos
   - Confidence scoring

3. **verify_dating_profile.py** - Dating verification
   - Detect catfishing
   - Age discrepancy detection

4. **score_calculator.py** - Score calculation
   - Behavior scoring weights
   - Trust indicators
   - Score breakdown

5. **database.py** - Data storage
   - Person identities
   - Social profiles
   - Behavior records
   - Query functions

6. **crawler.py** - Social network crawling
   - Multi-platform search
   - Profile discovery
   - Behavior analysis

## Workflow Example

### 1. Upload Photo
```bash
python3 socialscore.py photo.jpg --demographics --json > analysis.json
```

**Output:**
```json
{
  "face_detection": {
    "face_count": 1,
    "faces": [{
      "encoding_hash": "a1b2c3d4...",
      "location": {...}
    }]
  },
  "demographics": {
    "age": 28,
    "gender": "Male"
  }
}
```

### 2. Search Social Networks
```bash
python3 find_person.py \
  --face-hash a1b2c3d4... \
  --regions us eu hk \
  --output profiles.json
```

**Finds:**
- Facebook profile
- Twitter account  
- Instagram account
- LinkedIn profile
- Weibo account (if in Asia)

### 3. Analyze Behavior
```bash
python3 analyze_behavior.py --profiles profiles.json
```

**Detects:**
- 5 instances of charity support (+50 points)
- 2 online fights (-20 points)
- 10 helpful comments (+20 points)
- 1 disability advocacy post (+15 points)

### 4. Calculate Score
```bash
python3 calculate_score.py --person-id person_12345
```

**Result:**
```
Social Score: 665/1000
Rating: Good
Trustworthy: Yes

Breakdown:
  Base: 500
  Behaviors: +65
  Platform Bonus: +25 (5 platforms)
  Verification Bonus: +75 (3 verified)

Positive Signs:
  ✓ Active on 5 platforms
  ✓ 3 verified profiles
  ✓ Supports charitable causes (5 instances)
  ✓ Advocates for disability rights (1 instance)

Red Flags:
  ⚠️ Occasional online conflicts (2 instances)
```

### 5. Store in Database
```bash
python3 store_person.py \
  --person-id person_12345 \
  --profiles profiles.json \
  --behaviors behaviors.json
```

### 6. Query Later
```bash
# Lookup by face
python3 lookup.py --face new_photo.jpg

# Lookup by username
python3 lookup.py --platform twitter --username johndoe

# Get leaderboard
python3 leaderboard.py --top 100
```

## API Design (Future)

### REST API Endpoints

```
POST /api/analyze
- Upload photo
- Returns: face encoding, demographics

POST /api/search
- Body: {face_hash, username, regions}
- Returns: list of social profiles

GET /api/score/{person_id}
- Returns: social score, breakdown, trust indicators

POST /api/report
- Body: {person_id, behavior_type, evidence}
- Adds behavior record, recalculates score

GET /api/verify
- Query: profile_photo, verification_photo
- Returns: match/no-match, confidence

GET /api/leaderboard
- Query: limit, region
- Returns: top scores

GET /api/flagged
- Query: severity
- Returns: users with serious violations
```

## Privacy & Ethics

### Data Protection
- Face encodings stored, not photos
- Encrypted database
- Access logging
- GDPR/CCPA compliant

### Ethical Guidelines
✅ **Allowed:**
- Identity verification
- Fraud prevention
- Safety screening
- Catfish detection

❌ **Not Allowed:**
- Discrimination based on score
- Public shaming
- Unauthorized surveillance
- Selling data to third parties

### Legal Compliance
- Obtain consent for biometric data
- Right to be forgotten (GDPR)
- Data portability
- Transparent scoring criteria
- Appeal process for low scores

## Global Deployment

### Regional Considerations

**United States**
- CCPA compliance (California)
- BIPA compliance (Illinois)
- First Amendment protections

**European Union**
- GDPR compliance
- Right to explanation
- Data minimization
- Purpose limitation

**Hong Kong/Asia**
- PDPO compliance (HK)
- PIPL compliance (China)
- Cultural sensitivity
- Language support

## Monetization Models

### 1. B2C (Dating Apps)
- Premium verification badge ($4.99/month)
- Background check report ($9.99/each)
- Real-time verification ($1.99/check)

### 2. B2B (Enterprises)
- API access (tiered pricing)
- Bulk verification ($0.10/check)
- Custom integration
- White-label solution

### 3. Platform Fees
- Fraud insurance for verified users
- Dispute resolution service
- Identity recovery assistance

## Roadmap

### Phase 1: MVP (Current)
- ✅ Face detection & matching
- ✅ Dating profile verification
- ✅ Basic scoring system
- ✅ SQLite database

### Phase 2: Crawlers
- ⏳ Implement real API integrations
- ⏳ Web scraping for public profiles
- ⏳ Automated behavior detection
- ⏳ Real-time updates

### Phase 3: Scale
- ⏳ PostgreSQL migration
- ⏳ REST API
- ⏳ Web dashboard
- ⏳ Mobile apps

### Phase 4: AI Enhancement
- ⏳ GPT-4 behavior analysis
- ⏳ Sentiment analysis on posts
- ⏳ Predictive risk scoring
- ⏳ Anomaly detection

### Phase 5: Global
- ⏳ Multi-language support
- ⏳ Regional compliance
- ⏳ Local partnerships
- ⏳ Cross-border verification

## Technical Stack

**Current:**
- Python 3.x
- OpenCV, face_recognition
- DeepFace (demographics)
- SQLite
- Pillow, ImageHash

**Future:**
- FastAPI (REST API)
- PostgreSQL (production DB)
- Redis (caching)
- Celery (background tasks)
- React (web dashboard)
- React Native (mobile apps)

## Getting Started

```bash
# Install dependencies
pip3 install -r requirements.txt

# Test image analysis
python3 socialscore.py test_photo.jpg --demographics

# Test face matching
python3 compare_faces.py photo1.jpg photo2.jpg

# Test scoring system
python3 score_calculator.py

# Test database
python3 database.py

# Test crawlers
python3 crawler.py
```

## Contributing

This is a proof of concept. To productionize:
1. Implement real API integrations for social networks
2. Add web scraping with proper rate limiting
3. Build REST API with authentication
4. Create web dashboard
5. Deploy to cloud infrastructure
6. Implement proper security measures

## License & Disclaimer

This tool is for legitimate verification and safety purposes only. Users must:
- Obtain consent before analyzing biometric data
- Comply with all applicable laws
- Respect privacy rights
- Use ethically and responsibly

**Remember:** With great power comes great responsibility. This system can protect people from fraud and deception, but must be used ethically and legally.
