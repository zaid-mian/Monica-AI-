# phase4_complete_activity_tracking.py
# COMPLETE Phase 4 - Daily Activity Tracking & Analytics
# This integrates with your existing Monica system

import json
import datetime
import time
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict, deque
import threading
import os
from typing import Dict, List, Optional, Tuple
import logging


class MonicaActivityTracker:
    """Complete activity tracking system for Monica Elder Care"""

    def __init__(self, user_id="elder_user"):
        self.user_id = user_id
        self.db_path = "monica_activity_data.db"
        self.setup_database()

        # Activity tracking state
        self.current_activity = "unknown"
        self.activity_start_time = time.time()
        self.last_activity_change = time.time()

        # Daily metrics
        self.daily_metrics = self._init_daily_metrics()

        # Voice command mappings
        self.setup_voice_mappings()

        print("🎯 Monica Phase 4 - Activity Tracking INITIALIZED")
        print("📊 Features: Daily Activity, Mood Tracking, Health Analytics")

    def _init_daily_metrics(self):
        """Initialize daily metrics structure"""
        return {
            'date': datetime.datetime.now().date().isoformat(),
            'activities': defaultdict(int),
            'total_walking_minutes': 0,
            'total_sitting_minutes': 0,
            'total_standing_minutes': 0,
            'total_lying_minutes': 0,
            'total_sleeping_minutes': 0,
            'fall_count': 0,
            'medicine_taken': 0,
            'reminder_completions': 0,
            'social_interactions': 0,
            'mood_score': 0,
            'mood_entries': [],
            'activity_score': 0,
            'start_time': time.time(),
            'last_update': time.time()
        }

    def setup_voice_mappings(self):
        """Setup voice command mappings"""
        self.voice_mappings = {
            # Mood commands
            'happy': ('mood', 5), 'great': ('mood', 5), 'good': ('mood', 4),
            'fine': ('mood', 4), 'okay': ('mood', 3), 'alright': ('mood', 3),
            'tired': ('mood', 2), 'exhausted': ('mood', 2),
            'sad': ('mood', 1), 'pain': ('mood', 1), 'hurts': ('mood', 1),

            # Activity commands
            'sleep': ('activity', 'sleeping'), 'nap': ('activity', 'sleeping'),
            'sit': ('activity', 'sitting'), 'chair': ('activity', 'sitting'),
            'stand': ('activity', 'standing'), 'up': ('activity', 'standing'),
            'walk': ('activity', 'walking'), 'exercise': ('activity', 'walking'),
            'cook': ('activity', 'cooking'), 'kitchen': ('activity', 'cooking'),
            'read': ('activity', 'reading'), 'book': ('activity', 'reading'),
            'tv': ('activity', 'watching_tv'), 'television': ('activity', 'watching_tv'),
            'rest': ('activity', 'resting'), 'lie down': ('activity', 'resting'),

            # Social activities
            'phone': ('social', 'phone_call'), 'call': ('social', 'phone_call'),
            'visitor': ('social', 'visitor'), 'family': ('social', 'visitor')
        }

    def setup_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Daily activities table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                date TEXT,
                activity_type TEXT,
                duration_minutes REAL,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                confidence REAL,
                auto_detected BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Daily summaries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                date TEXT UNIQUE,
                total_walking_minutes REAL DEFAULT 0,
                total_sitting_minutes REAL DEFAULT 0,
                total_standing_minutes REAL DEFAULT 0,
                total_lying_minutes REAL DEFAULT 0,
                total_sleeping_minutes REAL DEFAULT 0,
                fall_count INTEGER DEFAULT 0,
                medicine_taken INTEGER DEFAULT 0,
                reminder_completions INTEGER DEFAULT 0,
                social_interactions INTEGER DEFAULT 0,
                mood_score REAL DEFAULT 0,
                activity_score INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Mood entries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mood_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                date TEXT,
                mood_score INTEGER,
                mood_label TEXT,
                context TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()
        print("✅ Activity Database Ready")

    # ==================== VOICE COMMAND HANDLING ====================

    def process_voice_command(self, command: str) -> bool:
        """
        Process voice commands for activity tracking
        Returns: True if command was handled, False otherwise
        """
        if not command:
            return False

        command_lower = command.lower()

        # Check for activity/mood keywords
        for keyword, (command_type, value) in self.voice_mappings.items():
            if keyword in command_lower:
                if command_type == 'mood':
                    self.record_mood(value, command)
                    return True
                elif command_type == 'activity':
                    self.record_manual_activity(value, command)
                    return True
                elif command_type == 'social':
                    self.record_social_interaction(value, command)
                    return True

        # Special phrases
        if any(phrase in command_lower for phrase in ['how was my day', 'daily summary', 'today summary']):
            return 'summary'
        elif 'report activity' in command_lower:
            return 'report_activity'
        elif 'my mood' in command_lower or 'how am i' in command_lower:
            return 'mood_check'
        elif 'weekly report' in command_lower:
            return 'weekly_report'

        return False

    def record_mood(self, score: int, context: str = ""):
        """Record mood entry"""
        mood_labels = {5: "excellent", 4: "good", 3: "okay", 2: "tired", 1: "sad/pain"}
        label = mood_labels.get(score, "unknown")

        # Save to database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO mood_entries (user_id, date, mood_score, mood_label, context)
            VALUES (?, ?, ?, ?, ?)
        ''', (self.user_id, self.daily_metrics['date'], score, label, context))

        conn.commit()
        conn.close()

        # Update daily metrics
        self.daily_metrics['mood_entries'].append({
            'score': score,
            'label': label,
            'time': datetime.datetime.now().strftime("%H:%M"),
            'context': context
        })

        # Update average mood
        if self.daily_metrics['mood_entries']:
            total = sum(entry['score'] for entry in self.daily_metrics['mood_entries'])
            self.daily_metrics['mood_score'] = total / len(self.daily_metrics['mood_entries'])

        print(f"😊 Mood recorded: {label} (score: {score})")

    def record_manual_activity(self, activity_type: str, context: str = ""):
        """Record manually reported activity"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO daily_activities 
            (user_id, date, activity_type, duration_minutes, start_time, end_time, auto_detected)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            self.user_id,
            self.daily_metrics['date'],
            activity_type,
            0,  # Manual reports have 0 duration
            datetime.datetime.now().isoformat(),
            datetime.datetime.now().isoformat(),
            False  # Manual entry
        ))

        conn.commit()
        conn.close()

        # Update daily metrics
        self.daily_metrics['activities'][activity_type] += 1

        print(f"📝 Activity recorded: {activity_type}")

    def record_social_interaction(self, interaction_type: str, context: str = ""):
        """Record social interaction"""
        self.daily_metrics['social_interactions'] += 1
        self.record_manual_activity(f"social_{interaction_type}", context)
        print(f"👥 Social interaction: {interaction_type}")

    def record_medicine_taken(self, medicine_name: str = "medicine"):
        """Record medicine consumption"""
        self.daily_metrics['medicine_taken'] += 1
        self.record_manual_activity("medicine_taken", f"Taken {medicine_name}")
        print(f"💊 Medicine taken: {medicine_name}")

    def record_fall_incident(self):
        """Record fall incident"""
        self.daily_metrics['fall_count'] += 1
        self.record_manual_activity("fall_incident", "Fall detected by system")
        print("📉 Fall incident recorded")

    # ==================== AUTOMATIC ACTIVITY DETECTION ====================

    def detect_activity_from_pose(self, pose_data: Dict) -> str:
        """
        Detect activity from pose data (for Phase 3 integration)
        Returns: activity type string
        """
        posture = pose_data.get('posture', 'unknown')
        velocity = pose_data.get('velocity', 0)

        if posture == "lying_down":
            return "sleeping" if velocity < 0.01 else "resting"
        elif posture == "sitting":
            return "sitting_active" if velocity > 0.05 else "sitting"
        elif "standing" in posture:
            return "walking" if velocity > 0.1 else "standing"
        elif "bending" in posture:
            return "bending"

        return "unknown"

    def update_auto_activity(self, pose_data: Dict):
        """Update activity based on pose detection"""
        new_activity = self.detect_activity_from_pose(pose_data)
        current_time = time.time()

        # Check if activity changed
        if new_activity != self.current_activity and new_activity != "unknown":
            # Save previous activity duration
            if self.current_activity != "unknown":
                duration = (current_time - self.activity_start_time) / 60  # Convert to minutes
                self._save_auto_activity(self.current_activity, duration)

            # Start new activity
            self.current_activity = new_activity
            self.activity_start_time = current_time
            self.last_activity_change = current_time

            print(f"🔄 Auto-activity: {self.current_activity}")

    def _save_auto_activity(self, activity_type: str, duration_minutes: float):
        """Save auto-detected activity to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO daily_activities 
            (user_id, date, activity_type, duration_minutes, start_time, end_time, auto_detected, confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            self.user_id,
            self.daily_metrics['date'],
            activity_type,
            duration_minutes,
            datetime.datetime.fromtimestamp(self.activity_start_time).isoformat(),
            datetime.datetime.fromtimestamp(time.time()).isoformat(),
            True,  # Auto-detected
            0.8  # Confidence
        ))

        conn.commit()
        conn.close()

        # Update daily metrics
        if activity_type == "walking":
            self.daily_metrics['total_walking_minutes'] += duration_minutes
        elif activity_type == "sitting" or activity_type == "sitting_active":
            self.daily_metrics['total_sitting_minutes'] += duration_minutes
        elif activity_type == "standing":
            self.daily_metrics['total_standing_minutes'] += duration_minutes
        elif activity_type == "sleeping" or activity_type == "resting":
            self.daily_metrics['total_lying_minutes'] += duration_minutes
            if activity_type == "sleeping":
                self.daily_metrics['total_sleeping_minutes'] += duration_minutes

    # ==================== ANALYTICS & REPORTS ====================

    def get_daily_summary(self) -> Dict:
        """Get comprehensive daily summary"""
        # Calculate activity score
        self._calculate_activity_score()

        return {
            'date': self.daily_metrics['date'],
            'walking_minutes': round(self.daily_metrics['total_walking_minutes'], 1),
            'sitting_minutes': round(self.daily_metrics['total_sitting_minutes'], 1),
            'standing_minutes': round(self.daily_metrics['total_standing_minutes'], 1),
            'sleeping_minutes': round(self.daily_metrics['total_sleeping_minutes'], 1),
            'fall_count': self.daily_metrics['fall_count'],
            'medicine_taken': self.daily_metrics['medicine_taken'],
            'social_interactions': self.daily_metrics['social_interactions'],
            'mood_score': round(self.daily_metrics['mood_score'], 1),
            'activity_score': self.daily_metrics['activity_score'],
            'current_activity': self.current_activity,
            'current_duration': round((time.time() - self.activity_start_time) / 60, 1),
            'most_common_activity': max(self.daily_metrics['activities'].items(), key=lambda x: x[1])[0] if
            self.daily_metrics['activities'] else "unknown"
        }

    def _calculate_activity_score(self):
        """Calculate daily activity score (0-100)"""
        # Base on walking and standing time
        active_minutes = self.daily_metrics['total_walking_minutes'] + (
                    self.daily_metrics['total_standing_minutes'] * 0.5)

        # Ideal: 2 hours of activity = 100 points
        score = min(active_minutes / 120 * 100, 100)

        # Bonus for good mood
        if self.daily_metrics['mood_score'] >= 4:
            score = min(score + 10, 100)

        self.daily_metrics['activity_score'] = int(score)

    def get_voice_summary(self) -> str:
        """Get daily summary as spoken text"""
        summary = self.get_daily_summary()

        messages = []

        # Activity summary
        if summary['walking_minutes'] > 30:
            messages.append(f"You walked for {int(summary['walking_minutes'])} minutes today - great job!")
        elif summary['walking_minutes'] > 10:
            messages.append(f"You had {int(summary['walking_minutes'])} minutes of walking")
        else:
            messages.append("You had a relaxed day with minimal walking")

        # Sleep summary
        if summary['sleeping_minutes'] > 360:
            messages.append(f"You slept well for {summary['sleeping_minutes'] / 60:.1f} hours")

        # Medicine
        if summary['medicine_taken'] > 0:
            messages.append(f"You took medicine {summary['medicine_taken']} times")

        # Falls
        if summary['fall_count'] > 0:
            messages.append(f"Be careful - you had {summary['fall_count']} falls today")
        else:
            messages.append("Great - no falls today!")

        # Mood
        if summary['mood_score'] >= 4:
            messages.append("You seemed to be in good spirits today!")
        elif summary['mood_score'] <= 2 and summary['mood_score'] > 0:
            messages.append("You seemed a bit down today")

        # Activity score
        if summary['activity_score'] > 70:
            messages.append("Excellent activity level today!")
        elif summary['activity_score'] > 40:
            messages.append("Good activity level today")

        return ". ".join(messages)

    def generate_weekly_report(self, days: int = 7) -> str:
        """Generate weekly health report"""
        try:
            conn = sqlite3.connect(self.db_path)

            query = f'''
                SELECT date, activity_score, mood_score, total_walking_minutes, 
                       total_sleeping_minutes, fall_count, medicine_taken
                FROM daily_summaries 
                WHERE date >= date('now', '-{days} days')
                ORDER BY date
            '''

            df = pd.read_sql_query(query, conn)
            conn.close()

            if df.empty:
                return "No data available for weekly report."

            # Create simple report
            avg_activity = df['activity_score'].mean()
            avg_mood = df['mood_score'].mean()
            total_falls = df['fall_count'].sum()
            avg_sleep = df['total_sleeping_minutes'].mean() / 60

            report = f"""
📊 WEEKLY HEALTH REPORT ({days} days)
================================
🏃 Average Activity Score: {avg_activity:.1f}/100
😊 Average Mood: {avg_mood:.1f}/5
😴 Average Sleep: {avg_sleep:.1f} hours/day
💊 Medicine Taken: {df['medicine_taken'].sum()} times
⚠️ Total Falls: {total_falls}
📈 Trend: {'Improving' if avg_activity > 50 else 'Stable' if avg_activity > 30 else 'Needs improvement'}
            """

            return report.strip()

        except Exception as e:
            return f"Error generating report: {e}"

    def save_daily_data(self):
        """Save daily data to database"""
        summary = self.get_daily_summary()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO daily_summaries 
            (user_id, date, total_walking_minutes, total_sitting_minutes, total_standing_minutes,
             total_lying_minutes, total_sleeping_minutes, fall_count, medicine_taken,
             reminder_completions, social_interactions, mood_score, activity_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            self.user_id,
            summary['date'],
            summary['walking_minutes'],
            summary['sitting_minutes'],
            summary['standing_minutes'],
            summary['sleeping_minutes'] + (summary['sleeping_minutes'] * 0.3),  # Estimate lying time
            summary['sleeping_minutes'],
            summary['fall_count'],
            summary['medicine_taken'],
            summary.get('reminder_completions', 0),
            summary['social_interactions'],
            summary['mood_score'],
            summary['activity_score']
        ))

        conn.commit()
        conn.close()

        print(f"💾 Daily data saved for {summary['date']}")

    def auto_save(self):
        """Auto-save data (call this periodically)"""
        self.save_daily_data()


# ==================== INTEGRATION WITH EXISTING CODE ====================

# How to integrate with your existing Monica class:
"""
# Add this to your existing MonicaFixedSpeech class (phase2):

class MonicaFixedSpeech:
    def __init__(self):
        # ... your existing code ...
        self.activity_tracker = MonicaActivityTracker()

    def handle_command(self, command):
        # First, try activity tracking commands
        activity_result = self.activity_tracker.process_voice_command(command)

        if activity_result == 'summary':
            summary = self.activity_tracker.get_voice_summary()
            self.speak(summary)
            return True
        elif activity_result == 'report_activity':
            self.speak("What activity would you like to report?")
            response = self.listen_elder_friendly()
            if response:
                # Simple activity mapping
                if 'walk' in response: self.activity_tracker.record_manual_activity('walking', response)
                elif 'sit' in response: self.activity_tracker.record_manual_activity('sitting', response)
                elif 'sleep' in response: self.activity_tracker.record_manual_activity('sleeping', response)
                elif 'stand' in response: self.activity_tracker.record_manual_activity('standing', response)
                else: self.activity_tracker.record_manual_activity('general', response)
                self.speak("Activity recorded!")
            return True
        elif activity_result == 'mood_check':
            self.speak("How are you feeling? Say happy, good, okay, tired, or sad.")
            response = self.listen_elder_friendly()
            if response:
                self.activity_tracker.process_voice_command(response)
                self.speak("Thank you for sharing!")
            return True
        elif activity_result == 'weekly_report':
            report = self.activity_tracker.generate_weekly_report()
            print(report)  # Show in console
            self.speak("Weekly report generated in console!")
            return True
        elif activity_result is True:
            # Command was handled by activity tracker
            return True

        # ... continue with your existing command handling ...
"""

# How to integrate with fall detection (phase3):
"""
# Add this to your ImprovedElderCareSystem class:

class ImprovedElderCareSystem:
    def __init__(self):
        # ... your existing code ...
        self.activity_tracker = MonicaActivityTracker()

    def enhanced_video_analysis_pipeline(self):
        while self.is_running:
            # ... your existing pose detection ...

            # Add activity tracking
            self.activity_tracker.update_auto_activity(pose_data)

            # Track falls
            if pose_data.get('fall_detected', False):
                self.activity_tracker.record_fall_incident()
"""

# ==================== USAGE EXAMPLE ====================

if __name__ == "__main__":
    # Test the activity tracker
    tracker = MonicaActivityTracker()

    # Test voice commands
    test_commands = [
        "I'm feeling happy today",
        "I'm going for a walk",
        "I'm tired",
        "I just took my medicine",
        "How was my day?"
    ]

    for cmd in test_commands:
        print(f"\nCommand: '{cmd}'")
        result = tracker.process_voice_command(cmd)
        if result == 'summary':
            print("SUMMARY:", tracker.get_voice_summary())

    # Generate report
    print("\n" + "=" * 50)
    print("WEEKLY REPORT:")
    print(tracker.generate_weekly_report())
    print("=" * 50)

    # Save data
    tracker.save_daily_data()
    print("✅ Data saved successfully!")