#!/usr/bin/env python3
"""
SocialScore Database
Store and query person identities, profiles, and social scores globally
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from score_calculator import PersonIdentity, SocialProfile, BehaviorRecord, BehaviorType, SocialScoreCalculator


class SocialScoreDatabase:
    """SQLite database for storing social scores"""
    
    def __init__(self, db_path: str = "socialscore.db"):
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute('PRAGMA foreign_keys = ON')
        
        cursor = self.conn.cursor()
        
        # Persons table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS persons (
                person_id TEXT PRIMARY KEY,
                face_encoding_hash TEXT UNIQUE,
                face_encoding_json TEXT,
                estimated_age INTEGER,
                estimated_gender TEXT,
                social_score INTEGER DEFAULT 500,
                last_score_update TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Social profiles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS social_profiles (
                profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT NOT NULL,
                platform TEXT NOT NULL,
                profile_url TEXT,
                username TEXT,
                display_name TEXT,
                profile_photo_url TEXT,
                verified BOOLEAN DEFAULT 0,
                follower_count INTEGER DEFAULT 0,
                following_count INTEGER DEFAULT 0,
                post_count INTEGER DEFAULT 0,
                account_created TIMESTAMP,
                last_active TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons(person_id),
                UNIQUE(person_id, platform, username)
            )
        ''')
        
        # Behaviors table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS behaviors (
                behavior_id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT NOT NULL,
                behavior_type TEXT NOT NULL,
                platform TEXT NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                evidence_url TEXT,
                description TEXT,
                severity INTEGER DEFAULT 1,
                verified BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons(person_id)
            )
        ''')
        
        # Tags table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tags (
                tag_id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id TEXT NOT NULL,
                tag TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons(person_id)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_face_hash ON persons(face_encoding_hash)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_social_score ON persons(social_score)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_platform ON social_profiles(platform)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_behavior_type ON behaviors(behavior_type)')
        
        self.conn.commit()
    
    def add_person(self, person: PersonIdentity) -> str:
        """Add a new person to database"""
        cursor = self.conn.cursor()
        
        face_encoding_json = json.dumps(person.primary_face_encoding) if person.primary_face_encoding else None
        
        cursor.execute('''
            INSERT INTO persons
            (person_id, face_encoding_hash, face_encoding_json, estimated_age, 
             estimated_gender, social_score, last_score_update, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(person_id) DO UPDATE SET
                face_encoding_hash = excluded.face_encoding_hash,
                face_encoding_json = excluded.face_encoding_json,
                estimated_age = excluded.estimated_age,
                estimated_gender = excluded.estimated_gender,
                social_score = excluded.social_score,
                last_score_update = excluded.last_score_update,
                updated_at = CURRENT_TIMESTAMP
        ''', (
            person.person_id,
            person.face_encoding_hash or None,
            face_encoding_json,
            person.estimated_age,
            person.estimated_gender,
            person.social_score,
            person.last_score_update
        ))
        
        self.conn.commit()
        return person.person_id
    
    def add_profile(self, person_id: str, profile: SocialProfile):
        """Add a social media profile to a person"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO social_profiles
            (person_id, platform, profile_url, username, display_name, profile_photo_url,
             verified, follower_count, following_count, post_count, account_created, last_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(person_id, platform, username) DO UPDATE SET
                profile_url = excluded.profile_url,
                display_name = excluded.display_name,
                profile_photo_url = excluded.profile_photo_url,
                verified = excluded.verified,
                follower_count = excluded.follower_count,
                following_count = excluded.following_count,
                post_count = excluded.post_count,
                account_created = excluded.account_created,
                last_active = excluded.last_active
        ''', (
            person_id, profile.platform, profile.profile_url, profile.username,
            profile.display_name, profile.profile_photo_url, profile.verified,
            profile.follower_count, profile.following_count, profile.post_count,
            profile.account_created, profile.last_active
        ))
        
        self.conn.commit()
    
    def add_behavior(self, person_id: str, behavior: BehaviorRecord):
        """Record a behavior for a person"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            INSERT INTO behaviors
            (person_id, behavior_type, platform, timestamp, evidence_url, 
             description, severity, verified)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            person_id, behavior.behavior_type.value, behavior.platform,
            behavior.timestamp, behavior.evidence_url, behavior.description,
            behavior.severity, behavior.verified
        ))
        
        self.conn.commit()
    
    def find_person_by_face(self, face_encoding_hash: str) -> Optional[PersonIdentity]:
        """Find a person by their face encoding hash"""
        cursor = self.conn.cursor()
        
        cursor.execute('SELECT * FROM persons WHERE face_encoding_hash = ?', (face_encoding_hash,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        return self._row_to_person(row)
    
    def find_person_by_id(self, person_id: str) -> Optional[PersonIdentity]:
        """Find a person by their ID"""
        cursor = self.conn.cursor()
        
        cursor.execute('SELECT * FROM persons WHERE person_id = ?', (person_id,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        return self._row_to_person(row)
    
    def search_by_platform(self, platform: str, username: str) -> List[PersonIdentity]:
        """Search for people by platform and username"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT p.* FROM persons p
            JOIN social_profiles sp ON p.person_id = sp.person_id
            WHERE sp.platform = ? AND sp.username = ?
        ''', (platform, username))
        
        return [self._row_to_person(row) for row in cursor.fetchall()]
    
    def get_top_scores(self, limit: int = 100) -> List[PersonIdentity]:
        """Get people with highest social scores"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT * FROM persons 
            ORDER BY social_score DESC 
            LIMIT ?
        ''', (limit,))
        
        return [self._row_to_person(row) for row in cursor.fetchall()]
    
    def get_bottom_scores(self, limit: int = 100) -> List[PersonIdentity]:
        """Get people with lowest social scores"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT * FROM persons 
            ORDER BY social_score ASC 
            LIMIT ?
        ''', (limit,))
        
        return [self._row_to_person(row) for row in cursor.fetchall()]
    
    def get_flagged_users(self, min_severity: int = 3) -> List[PersonIdentity]:
        """Get users with serious negative behaviors"""
        cursor = self.conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT p.* FROM persons p
            JOIN behaviors b ON p.person_id = b.person_id
            WHERE b.behavior_type IN ('harassment', 'hate_speech', 'scam_attempt', 'catfish')
            AND b.severity >= ?
            ORDER BY p.social_score ASC
        ''', (min_severity,))
        
        return [self._row_to_person(row) for row in cursor.fetchall()]
    
    def update_score(self, person_id: str):
        """Recalculate and update a person's social score"""
        person = self.find_person_by_id(person_id)
        if not person:
            return
        
        calculator = SocialScoreCalculator()
        new_score = calculator.calculate_score(person)
        
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE persons 
            SET social_score = ?, last_score_update = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE person_id = ?
        ''', (new_score, person_id))
        
        self.conn.commit()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        cursor = self.conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as total FROM persons')
        total_persons = cursor.fetchone()['total']
        
        cursor.execute('SELECT AVG(social_score) as avg_score FROM persons')
        avg_score = cursor.fetchone()['avg_score'] or 500
        
        cursor.execute('SELECT COUNT(*) as total FROM social_profiles')
        total_profiles = cursor.fetchone()['total']
        
        cursor.execute('SELECT COUNT(*) as total FROM behaviors')
        total_behaviors = cursor.fetchone()['total']
        
        cursor.execute('''
            SELECT platform, COUNT(*) as count 
            FROM social_profiles 
            GROUP BY platform 
            ORDER BY count DESC
        ''')
        platforms = {row['platform']: row['count'] for row in cursor.fetchall()}
        
        return {
            'total_persons': total_persons,
            'average_score': round(avg_score, 2),
            'total_profiles': total_profiles,
            'total_behaviors': total_behaviors,
            'platforms': platforms
        }
    
    def _row_to_person(self, row) -> PersonIdentity:
        """Convert database row to PersonIdentity object"""
        person = PersonIdentity(
            person_id=row['person_id'],
            face_encoding_hash=row['face_encoding_hash'],
            estimated_age=row['estimated_age'],
            estimated_gender=row['estimated_gender'],
            social_score=row['social_score'],
            last_score_update=self._parse_datetime(row['last_score_update'])
        )
        
        if row['face_encoding_json']:
            person.primary_face_encoding = json.loads(row['face_encoding_json'])
        
        # Load profiles
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM social_profiles WHERE person_id = ?', (row['person_id'],))
        for profile_row in cursor.fetchall():
            person.profiles.append(SocialProfile(
                platform=profile_row['platform'],
                profile_url=profile_row['profile_url'],
                username=profile_row['username'],
                display_name=profile_row['display_name'],
                profile_photo_url=profile_row['profile_photo_url'],
                verified=bool(profile_row['verified']),
                follower_count=profile_row['follower_count'],
                following_count=profile_row['following_count'],
                post_count=profile_row['post_count'],
                account_created=self._parse_datetime(profile_row['account_created']),
                last_active=self._parse_datetime(profile_row['last_active'])
            ))
        
        # Load behaviors
        cursor.execute('SELECT * FROM behaviors WHERE person_id = ?', (row['person_id'],))
        for behavior_row in cursor.fetchall():
            person.behaviors.append(BehaviorRecord(
                behavior_type=BehaviorType(behavior_row['behavior_type']),
                platform=behavior_row['platform'],
                timestamp=self._parse_datetime(behavior_row['timestamp']),
                evidence_url=behavior_row['evidence_url'],
                description=behavior_row['description'],
                severity=behavior_row['severity'],
                verified=bool(behavior_row['verified'])
            ))
        
        # Load tags
        cursor.execute('SELECT tag FROM tags WHERE person_id = ?', (row['person_id'],))
        person.tags = [row['tag'] for row in cursor.fetchall()]
        
        return person

    @staticmethod
    def _parse_datetime(value):
        """Convert SQLite timestamp text back to datetime objects."""
        if value is None or isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return value
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()


# Example usage
if __name__ == "__main__":
    # Keep the example self-contained and avoid leaving a database artifact in
    # the caller's working directory.
    db = SocialScoreDatabase(":memory:")
    
    # Create test person
    person = PersonIdentity(
        person_id="person_001",
        face_encoding_hash="hash_123",
        estimated_age=30,
        estimated_gender="Male"
    )
    
    # Add person
    db.add_person(person)
    
    # Add profiles
    profile1 = SocialProfile(
        platform="facebook",
        profile_url="https://facebook.com/user1",
        username="user1",
        display_name="John Doe",
        verified=True,
        follower_count=1000,
        account_created=datetime(2015, 1, 1)
    )
    db.add_profile(person.person_id, profile1)
    
    profile2 = SocialProfile(
        platform="twitter",
        profile_url="https://twitter.com/user1",
        username="user1",
        display_name="John Doe",
        verified=False,
        follower_count=500,
        account_created=datetime(2016, 1, 1)
    )
    db.add_profile(person.person_id, profile2)
    
    # Add behaviors
    behavior1 = BehaviorRecord(
        behavior_type=BehaviorType.DISABILITY_ADVOCACY,
        platform="facebook",
        timestamp=datetime.now(),
        description="Advocates for accessibility",
        severity=3,
        verified=True
    )
    db.add_behavior(person.person_id, behavior1)
    
    # Update score
    db.update_score(person.person_id)
    
    # Retrieve person
    retrieved = db.find_person_by_id(person.person_id)
    print(f"Person: {retrieved.person_id}")
    print(f"Score: {retrieved.social_score}")
    print(f"Profiles: {len(retrieved.profiles)}")
    print(f"Behaviors: {len(retrieved.behaviors)}")
    
    # Get stats
    stats = db.get_statistics()
    print(f"\nDatabase Statistics:")
    print(f"  Total Persons: {stats['total_persons']}")
    print(f"  Average Score: {stats['average_score']}")
    print(f"  Total Profiles: {stats['total_profiles']}")
    print(f"  Platforms: {stats['platforms']}")
    
    db.close()
