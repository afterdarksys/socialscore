#!/usr/bin/env python3
"""
SocialScore Calculation Engine
Calculate reputation scores based on social media presence and behavior
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum


class BehaviorType(Enum):
    """Types of online behaviors that affect score"""
    # Positive behaviors
    HELPFUL_COMMENT = "helpful_comment"
    CHARITY_SUPPORT = "charity_support"
    DISABILITY_ADVOCACY = "disability_advocacy"
    COMMUNITY_SERVICE = "community_service"
    POSITIVE_TAG = "positive_tag"
    VERIFIED_PROFILE = "verified_profile"
    
    # Negative behaviors
    ONLINE_FIGHT = "online_fight"
    HARASSMENT = "harassment"
    MISINFORMATION = "misinformation"
    HATE_SPEECH = "hate_speech"
    SCAM_ATTEMPT = "scam_attempt"
    FAKE_PROFILE = "fake_profile"
    CATFISH = "catfish"
    
    # Neutral but tracked
    PROFILE_FOUND = "profile_found"
    TAGGED_IN_PHOTO = "tagged_in_photo"
    POST_ACTIVITY = "post_activity"


@dataclass
class BehaviorRecord:
    """Record of a single behavior on a social network"""
    behavior_type: BehaviorType
    platform: str  # e.g., "facebook", "twitter", "instagram"
    timestamp: datetime
    evidence_url: str = ""
    description: str = ""
    severity: int = 1  # 1-5, higher = more severe/impactful
    verified: bool = False  # Has this been verified by moderators


@dataclass
class SocialProfile:
    """A person's profile on a specific social network"""
    platform: str
    profile_url: str
    username: str
    display_name: str
    profile_photo_url: str = ""
    face_encoding_hash: str = ""
    verified: bool = False
    follower_count: int = 0
    following_count: int = 0
    post_count: int = 0
    account_created: datetime = None
    last_active: datetime = None


@dataclass
class PersonIdentity:
    """A unique person across multiple platforms"""
    person_id: str  # Unique identifier
    primary_face_encoding: List[float] = field(default_factory=list)
    face_encoding_hash: str = ""
    profiles: List[SocialProfile] = field(default_factory=list)
    behaviors: List[BehaviorRecord] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    
    # Demographic info (optional)
    estimated_age: int = None
    estimated_gender: str = None
    
    # Scoring
    social_score: int = 500  # Start at neutral 500 (range: 0-1000)
    last_score_update: datetime = None


class SocialScoreCalculator:
    """Calculate social scores based on behaviors"""
    
    # Scoring weights
    WEIGHTS = {
        # Positive behaviors
        BehaviorType.HELPFUL_COMMENT: 2,
        BehaviorType.CHARITY_SUPPORT: 10,
        BehaviorType.DISABILITY_ADVOCACY: 15,
        BehaviorType.COMMUNITY_SERVICE: 20,
        BehaviorType.POSITIVE_TAG: 5,
        BehaviorType.VERIFIED_PROFILE: 25,
        
        # Negative behaviors
        BehaviorType.ONLINE_FIGHT: -10,
        BehaviorType.HARASSMENT: -50,
        BehaviorType.MISINFORMATION: -30,
        BehaviorType.HATE_SPEECH: -100,
        BehaviorType.SCAM_ATTEMPT: -75,
        BehaviorType.FAKE_PROFILE: -50,
        BehaviorType.CATFISH: -100,
        
        # Neutral
        BehaviorType.PROFILE_FOUND: 1,
        BehaviorType.TAGGED_IN_PHOTO: 0,
        BehaviorType.POST_ACTIVITY: 0,
    }

    @staticmethod
    def _coerce_datetime(value: Union[datetime, str, None]) -> Optional[datetime]:
        """Return a datetime for database/ISO values, or None if unavailable."""
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    @staticmethod
    def _new_account_penalty(profiles: List[SocialProfile]) -> int:
        """Calculate the new-account penalty from profiles with known dates."""
        creation_dates = [
            parsed
            for profile in profiles
            if (parsed := SocialScoreCalculator._coerce_datetime(profile.account_created))
            is not None
        ]
        if not creation_dates:
            return 0

        ages = []
        for created_at in creation_dates:
            now = datetime.now(tz=created_at.tzinfo) if created_at.tzinfo else datetime.now()
            ages.append(max(0, (now - created_at).days))

        return -20 if sum(ages) / len(ages) < 30 else 0
    
    @staticmethod
    def calculate_score(person: PersonIdentity) -> int:
        """
        Calculate total social score for a person.
        
        Base score: 500
        Range: 0-1000
        """
        score = 500  # Start neutral
        
        # Add/subtract based on behaviors
        for behavior in person.behaviors:
            weight = SocialScoreCalculator.WEIGHTS.get(behavior.behavior_type, 0)
            
            # Apply severity multiplier
            adjusted_weight = weight * behavior.severity
            
            # Verified behaviors count more
            if behavior.verified:
                adjusted_weight *= 1.5
            
            score += adjusted_weight
        
        # Bonus for multiple verified platforms
        verified_platforms = sum(1 for p in person.profiles if p.verified)
        score += verified_platforms * 10
        
        # Bonus for presence on multiple platforms (shows real person)
        platform_bonus = min(len(person.profiles) * 5, 50)  # Cap at 50
        score += platform_bonus
        
        # Penalty for brand new accounts (possible fake)
        score += SocialScoreCalculator._new_account_penalty(person.profiles)
        
        # Clamp score to 0-1000
        score = max(0, min(1000, score))
        
        return int(score)
    
    @staticmethod
    def get_score_rating(score: int) -> str:
        """Convert numeric score to rating"""
        if score >= 900:
            return "Exceptional"
        elif score >= 800:
            return "Excellent"
        elif score >= 700:
            return "Very Good"
        elif score >= 600:
            return "Good"
        elif score >= 500:
            return "Average"
        elif score >= 400:
            return "Below Average"
        elif score >= 300:
            return "Poor"
        elif score >= 200:
            return "Very Poor"
        else:
            return "Extremely Poor"
    
    @staticmethod
    def get_score_breakdown(person: PersonIdentity) -> Dict[str, Any]:
        """Get detailed breakdown of score calculation"""
        breakdown = {
            "base_score": 500,
            "behavior_points": {},
            "platform_bonus": 0,
            "verification_bonus": 0,
            "penalties": {},
            "total": 0
        }
        
        # Calculate behavior points by category
        for behavior in person.behaviors:
            category = behavior.behavior_type.value
            weight = SocialScoreCalculator.WEIGHTS.get(behavior.behavior_type, 0)
            adjusted = weight * behavior.severity
            if behavior.verified:
                adjusted *= 1.5
            
            if category not in breakdown["behavior_points"]:
                breakdown["behavior_points"][category] = 0
            breakdown["behavior_points"][category] += adjusted
        
        # Platform bonuses
        breakdown["platform_bonus"] = min(len(person.profiles) * 5, 50)
        breakdown["verification_bonus"] = sum(1 for p in person.profiles if p.verified) * 10
        new_account_penalty = SocialScoreCalculator._new_account_penalty(person.profiles)
        if new_account_penalty:
            breakdown["penalties"]["new_accounts"] = new_account_penalty
        
        # Calculate total
        total = breakdown["base_score"]
        total += sum(breakdown["behavior_points"].values())
        total += breakdown["platform_bonus"]
        total += breakdown["verification_bonus"]
        total += sum(breakdown["penalties"].values())
        
        breakdown["total"] = max(0, min(1000, int(total)))
        
        return breakdown


class TrustIndicators:
    """Indicators that affect trustworthiness"""
    
    @staticmethod
    def is_trustworthy(person: PersonIdentity) -> Dict[str, Any]:
        """Evaluate trustworthiness indicators"""
        indicators = {
            "score": person.social_score,
            "trustworthy": person.social_score >= 600,
            "flags": [],
            "positive_signs": [],
            "warnings": []
        }
        
        # Positive signs
        if len(person.profiles) >= 3:
            indicators["positive_signs"].append(f"Active on {len(person.profiles)} platforms")
        
        verified_count = sum(1 for p in person.profiles if p.verified)
        if verified_count > 0:
            indicators["positive_signs"].append(f"{verified_count} verified profile(s)")
        
        advocacy = [b for b in person.behaviors if b.behavior_type == BehaviorType.DISABILITY_ADVOCACY]
        if len(advocacy) > 0:
            indicators["positive_signs"].append(f"Advocates for disability rights ({len(advocacy)} instances)")
        
        charity = [b for b in person.behaviors if b.behavior_type == BehaviorType.CHARITY_SUPPORT]
        if len(charity) > 0:
            indicators["positive_signs"].append(f"Supports charitable causes ({len(charity)} instances)")
        
        # Red flags
        fights = [b for b in person.behaviors if b.behavior_type == BehaviorType.ONLINE_FIGHT]
        if len(fights) >= 5:
            indicators["flags"].append(f"⚠️ Frequent online conflicts ({len(fights)} instances)")
        
        harassment = [b for b in person.behaviors if b.behavior_type == BehaviorType.HARASSMENT]
        if len(harassment) > 0:
            indicators["flags"].append(f"🚫 Harassment reported ({len(harassment)} instances)")
        
        catfish = [b for b in person.behaviors if b.behavior_type == BehaviorType.CATFISH]
        if len(catfish) > 0:
            indicators["flags"].append(f"🚨 Catfishing detected ({len(catfish)} instances)")
        
        scams = [b for b in person.behaviors if b.behavior_type == BehaviorType.SCAM_ATTEMPT]
        if len(scams) > 0:
            indicators["flags"].append(f"🚨 Scam attempts ({len(scams)} instances)")
        
        hate = [b for b in person.behaviors if b.behavior_type == BehaviorType.HATE_SPEECH]
        if len(hate) > 0:
            indicators["flags"].append(f"🚫 Hate speech ({len(hate)} instances)")
        
        # Warnings
        if len(person.profiles) == 0:
            indicators["warnings"].append("No social media presence found")
        elif len(person.profiles) == 1:
            indicators["warnings"].append("Limited social media presence")
        
        if person.social_score < 400:
            indicators["warnings"].append("Low trust score - proceed with caution")
        
        return indicators


# Example usage
if __name__ == "__main__":
    # Create a test person
    person = PersonIdentity(
        person_id="test_001",
        face_encoding_hash="abc123",
    )
    
    # Add some profiles
    person.profiles.append(SocialProfile(
        platform="facebook",
        profile_url="https://facebook.com/user1",
        username="user1",
        display_name="John Doe",
        verified=True,
        follower_count=500,
        account_created=datetime(2015, 1, 1)
    ))
    
    person.profiles.append(SocialProfile(
        platform="twitter",
        profile_url="https://twitter.com/user1",
        username="user1",
        display_name="John Doe",
        verified=False,
        follower_count=200,
        account_created=datetime(2016, 1, 1)
    ))
    
    # Add positive behaviors
    person.behaviors.append(BehaviorRecord(
        behavior_type=BehaviorType.DISABILITY_ADVOCACY,
        platform="facebook",
        timestamp=datetime(2024, 1, 1),
        description="Shared disability rights awareness post",
        severity=3,
        verified=True
    ))
    
    person.behaviors.append(BehaviorRecord(
        behavior_type=BehaviorType.CHARITY_SUPPORT,
        platform="facebook",
        timestamp=datetime(2024, 2, 1),
        description="Donated to children's hospital",
        severity=2,
        verified=True
    ))
    
    # Add negative behavior
    person.behaviors.append(BehaviorRecord(
        behavior_type=BehaviorType.ONLINE_FIGHT,
        platform="twitter",
        timestamp=datetime(2024, 3, 1),
        description="Got into heated argument",
        severity=2,
        verified=True
    ))
    
    # Calculate score
    calculator = SocialScoreCalculator()
    score = calculator.calculate_score(person)
    rating = calculator.get_score_rating(score)
    breakdown = calculator.get_score_breakdown(person)
    trust = TrustIndicators.is_trustworthy(person)
    
    print(f"Social Score: {score}/1000")
    print(f"Rating: {rating}")
    print(f"\nTrustworthy: {trust['trustworthy']}")
    print(f"\nBreakdown:")
    print(f"  Base: {breakdown['base_score']}")
    print(f"  Behaviors: {sum(breakdown['behavior_points'].values())}")
    print(f"  Platform Bonus: {breakdown['platform_bonus']}")
    print(f"  Verification Bonus: {breakdown['verification_bonus']}")
    print(f"\nPositive Signs:")
    for sign in trust['positive_signs']:
        print(f"  ✓ {sign}")
    print(f"\nFlags:")
    for flag in trust['flags']:
        print(f"  {flag}")
