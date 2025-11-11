# phase2_enhanced.py - NEXT LEVEL VOICE ASSISTANT (FIXED VERSION)
import speech_recognition as sr
import pyttsx3
import datetime
import time
import threading
import re
import json
import os
import winsound
import random
import subprocess
import sys
import requests
import sqlite3
from typing import Dict, List, Optional
import logging
from emergency_alerts import EmergencyAlerts
# ENHANCED IMPORTS
try:
    from phase3 import MonicaActivityTracker
except ImportError:
    MonicaActivityTracker = None

try:
    import pygame
    from pygame import mixer

    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False


class MonicaEnhanced:
    def __init__(self):
        self.wake_word = "monica"
        self.is_listening = True
        self.is_active = False
        self.reminders = {}
        self.microphone = None

        # ENHANCED: User profile and memory
        self.user_profile = self.load_user_profile()
        self.conversation_context = []
        self.daily_insights = []

        # ENHANCED: Advanced TTS with emotional tones
        self.tts_method = self.detect_enhanced_tts_method()
        self.voice_emotion = "calm"  # calm, cheerful, urgent, comforting

        # ENHANCED: Smart reminder system
        self.smart_reminders = {
            'medication_schedule': [],
            'daily_routines': [],
            'appointments': []
        }

        # ENHANCED: Multi-modal communication
        self.communication_channels = {
            'voice': True,
            'visual': False,  # Could integrate with display
            'family_alerts': False  # For future integration
        }

        # Initialize STT with enhanced settings
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 400
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 1.2  # Longer for elderly speech

        # ENHANCED: Audio system for better sounds
        self.setup_enhanced_audio()

        # Load existing data - FIXED: Add missing methods
        self.load_reminders()
        self.load_smart_schedules()

        # emergency alert
        self.emergency_alerts = EmergencyAlerts()

        # ENHANCED: Activity Tracker with better integration
        if MonicaActivityTracker:
            self.activity_tracker = MonicaActivityTracker()
            print("✅ Enhanced Activity Tracker Integrated")
        else:
            self.activity_tracker = None
            print("⚠️ Activity Tracker Not Available")

        # ENHANCED: Multiple background services
        self.background_services = {
            'reminder_checker': threading.Thread(target=self.enhanced_reminder_checker, daemon=True),
            'proactive_agent': threading.Thread(target=self.proactive_care_agent, daemon=True),
            'health_monitor': threading.Thread(target=self.health_insights_agent, daemon=True)
        }

        for service in self.background_services.values():
            service.start()

        print("🎯 MONICA ENHANCED - AI Elder Care Companion")
        print("✅ Proactive monitoring activated")
        print("✅ Emotional intelligence enabled")
        print("✅ Smart scheduling ready")

        active_count = len([r for r in self.reminders.values() if not r.get('triggered', False)])
        print(f"📋 You have {active_count} active reminders")

        # ENHANCED: Welcome message with context
        self.speak_with_emotion(
            f"Hello {self.user_profile.get('name', 'there')}! I'm Monica, your enhanced care companion. I'm here to help with your reminders, health tracking, and daily activities.",
            "cheerful")

    # ADD ALL THE MISSING METHODS FROM ORIGINAL CODE
    def load_reminders(self):
        """Load reminders from JSON file"""
        try:
            if os.path.exists('reminders.json'):
                with open('reminders.json', 'r') as f:
                    self.reminders = json.load(f)
                active_count = len([r for r in self.reminders.values() if not r.get('triggered', False)])
                print(f"📋 Loaded {active_count} active reminders")
            else:
                self.reminders = {}
                print("📋 No existing reminders found")
        except Exception as e:
            print(f"❌ Load error: {e}")
            self.reminders = {}

    def save_reminders(self):
        """Save reminders to JSON file"""
        try:
            with open('reminders.json', 'w') as f:
                json.dump(self.reminders, f, indent=2)
            print("💾 Reminders saved")
        except Exception as e:
            print(f"❌ Save error: {e}")

    def extract_reminder_info(self, command):
        """Extract reminder text and time from command - FIXED VERSION"""
        print(f"🔍 DEBUG: Parsing command: '{command}'")

        # Check for special commands first
        if any(word in command for word in ["list", "my reminders", "what reminders", "show reminders"]):
            return "LIST_REMINDERS", "", False
        if "time" in command and ("what" in command or "tell" in command or "current" in command):
            return "GET_TIME", "", False
        if "date" in command and ("what" in command or "tell" in command or "today" in command):
            return "GET_DATE", "", False

        # Default values
        reminder_text = ""
        time_str = ""
        is_medicine = any(word in command for word in ["medicine", "pill", "medication", "tablet", "panadol", "drug"])

        # Extract time with various patterns - IMPROVED
        time_patterns = [
            r'(\d{1,2}:\d{2}\s*(?:a\.m\.|p\.m\.|am|pm))',
            r'(\d{1,2}\s*(?:a\.m\.|p\.m\.|am|pm))',
            r'at\s+(\d{1,2}:\d{2})',
            r'at\s+(\d{1,2})',
            r'(\d{1,2}:\d{2})',
            r'(\d{1,2})\s+(?:o\'clock|clock)',
            r'for\s+(\d{1,2}:\d{2})',
            r'for\s+(\d{1,2})',
        ]

        for pattern in time_patterns:
            matches = re.finditer(pattern, command, re.IGNORECASE)
            for match in matches:
                if match.group(1):
                    time_str = match.group(1).strip()
                    print(f"🔍 DEBUG: Found time: {time_str}")
                    break
            if time_str:
                break

        # Extract reminder text - IMPROVED LOGIC
        reminder_text = command.strip()

        # Remove common time-related phrases that might be mistaken for reminder text
        time_phrases_to_remove = [
            r'\d{1,2}:\d{2}\s*(?:a\.m\.|p\.m\.|am|pm)?',
            r'\d{1,2}\s*(?:a\.m\.|p\.m\.|am|pm)',
            r'at\s+\d{1,2}:\d{2}',
            r'at\s+\d{1,2}',
            r'for\s+\d{1,2}:\d{2}',
            r'for\s+\d{1,2}',
        ]

        for pattern in time_phrases_to_remove:
            reminder_text = re.sub(pattern, '', reminder_text, flags=re.IGNORECASE)

        # Remove trigger phrases - IMPROVED
        trigger_phrases = [
            "set a reminder for", "set reminder for", "remind me to", "remind me",
            "set alarm for", "alarm for", "i need to", "i have to", "please remind me to",
            "set a", "set", "reminder for", "create a reminder for", "make a reminder for"
        ]

        for phrase in trigger_phrases:
            if phrase in reminder_text.lower():
                reminder_text = reminder_text.lower().replace(phrase, '').strip()
                print(f"🔍 DEBUG: After removing '{phrase}': '{reminder_text}'")

        # Clean up the text
        reminder_text = re.sub(r'\s+at\s*$', '', reminder_text, flags=re.IGNORECASE)
        reminder_text = re.sub(r'^for\s+', '', reminder_text)
        reminder_text = re.sub(r'\s+', ' ', reminder_text).strip()

        # Remove any remaining time-related words
        time_words = ["am", "pm", "a.m.", "p.m.", "oclock", "o'clock", "clock"]
        for word in time_words:
            reminder_text = re.sub(r'\b' + word + r'\b', '', reminder_text, flags=re.IGNORECASE)

        reminder_text = reminder_text.strip()

        # If no specific text but it's medicine, set default
        if not reminder_text and is_medicine:
            reminder_text = "take your medicine"
        elif not reminder_text:
            # If we still have no text but have time, ask for clarification
            if time_str:
                return "NEEDS_CLARIFICATION", time_str, is_medicine

        print(f"🔍 DEBUG: Final extracted - Text: '{reminder_text}', Time: '{time_str}', Medicine: {is_medicine}")
        return reminder_text, time_str, is_medicine

    def parse_time_intelligent(self, time_str, command_context=""):
        """Intelligent time parsing for natural speech"""
        if not time_str:
            return None

        time_str = time_str.lower().strip()
        now = datetime.datetime.now()

        print(f"🔍 DEBUG: Parsing time: '{time_str}'")

        # Handle PM times
        if "p.m." in time_str or "pm" in time_str:
            match = re.search(r'(\d{1,2}):?(\d{2})?\s*(?:p\.m\.|pm)', time_str)
            if match:
                hour = int(match.group(1))
                minute = int(match.group(2)) if match.group(2) else 0
                if 1 <= hour <= 12:
                    if hour < 12:
                        hour += 12
                    return f"{hour:02d}:{minute:02d}"

        # Handle AM times
        if "a.m." in time_str or "am" in time_str:
            match = re.search(r'(\d{1,2}):?(\d{2})?\s*(?:a\.m\.|am)', time_str)
            if match:
                hour = int(match.group(1))
                minute = int(match.group(2)) if match.group(2) else 0
                if 1 <= hour <= 12:
                    if hour == 12:
                        hour = 0
                    return f"{hour:02d}:{minute:02d}"

        # Handle standard HH:MM format
        if ":" in time_str:
            match = re.search(r'(\d{1,2})\s*:\s*(\d{2})', time_str)
            if match:
                hour = int(match.group(1))
                minute = int(match.group(2))
                # If no AM/PM specified, assume PM for afternoon hours
                current_hour = now.hour
                if hour <= 12 and hour < current_hour:
                    hour += 12
                return f"{hour:02d}:{minute:02d}"

        # Handle simple hour format
        match = re.search(r'(\d{1,2})', time_str)
        if match:
            hour = int(match.group(1))
            # Assume PM for afternoon/evening hours if not specified
            current_hour = now.hour
            if hour <= 12 and current_hour >= 12 and hour < 12:
                hour += 12
            return f"{hour:02d}:00"

        return None

    def wait_for_wake_word(self):
        """Wait for the wake word 'Monica'"""
        if not self.microphone:
            self.initialize_microphone()

        print("🦻 Listening for wake word 'Monica'...")

        while not self.is_active:
            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=3)

                phrase = self.recognizer.recognize_google(audio).lower()
                print(f"🔍 Heard: {phrase}")

                if self.wake_word in phrase:
                    print("✅ Wake word detected!")
                    return True

            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except Exception as e:
                print(f"❌ Wake word listening error: {e}")
                time.sleep(1)

        return False

    # KEEP ALL THE ENHANCED METHODS FROM PREVIOUS CODE
    def detect_enhanced_tts_method(self):
        """Enhanced TTS detection with better voice selection"""
        methods = [
            ("pyttsx3", self.init_pyttsx3),
            ("sapi", self.init_sapi),
            ("powershell", self.init_powershell_tts)
        ]

        for method_name, init_func in methods:
            try:
                if init_func():
                    print(f"✅ Using enhanced TTS: {method_name}")
                    return method_name
            except Exception as e:
                print(f"❌ {method_name} failed: {e}")

        print("❌ No TTS method available - speech will be silent")
        return "none"

    def init_pyttsx3(self):
        """Initialize pyttsx3 with better voices"""
        try:
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')

            # Prefer female voices for better clarity
            for voice in voices:
                if 'zira' in voice.name.lower() or 'female' in voice.name.lower():
                    engine.setProperty('voice', voice.id)
                    break

            engine.setProperty('rate', 160)  # Slightly slower for clarity
            engine.setProperty('volume', 0.9)
            engine.say("Enhanced voice system activated")
            engine.runAndWait()
            return True
        except:
            return False

    def init_sapi(self):
        """Initialize SAPI with better settings"""
        try:
            import win32com.client
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Rate = -1  # Slower, clearer speech
            speaker.Volume = 100
            speaker.Speak("Enhanced voice ready")
            return True
        except:
            return False

    def init_powershell_tts(self):
        """Initialize PowerShell TTS"""
        try:
            result = subprocess.run([
                'powershell', '-Command',
                'Add-Type -AssemblyName System.Speech; $speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; $speak.Rate = -2; $speak.Speak("Enhanced system ready")'
            ], timeout=10, capture_output=True, shell=True)
            return result.returncode == 0
        except:
            return False

    def setup_enhanced_audio(self):
        """Setup enhanced audio system with better sounds"""
        if PYGAME_AVAILABLE:
            try:
                mixer.init()
                print("✅ Enhanced audio system initialized")
            except:
                print("⚠️ Pygame audio failed, using fallback")
        else:
            print("⚠️ Pygame not available, using basic audio")

    def speak_with_emotion(self, text, emotion="calm", play_sound=True):
        """Enhanced speech with emotional tones and better audio"""
        print(f"💬 Monica [{emotion}]: {text}")

        # Emotional tone adjustments
        tone_config = {
            "calm": {"rate": 160, "volume": 0.8},
            "cheerful": {"rate": 170, "volume": 0.9},
            "urgent": {"rate": 150, "volume": 1.0},
            "comforting": {"rate": 140, "volume": 0.7}
        }

        config = tone_config.get(emotion, tone_config["calm"])

        # Play appropriate sound
        if play_sound:
            self.play_enhanced_sound(emotion)
            time.sleep(0.3)

        # Speak with emotion
        success = self.enhanced_speak(text, config)
        if not success:
            self.fallback_speak(text)

    def play_enhanced_sound(self, sound_type):
        """Play enhanced sounds based on context"""
        try:
            if PYGAME_AVAILABLE and mixer.get_init():
                # Could load actual sound files here
                pass
            else:
                # Enhanced beep patterns
                sound_patterns = {
                    "calm": [(600, 300), (700, 200)],
                    "cheerful": [(800, 200), (1000, 200), (1200, 200)],
                    "urgent": [(1000, 100), (800, 100), (1000, 100), (800, 100)],
                    "comforting": [(500, 400), (600, 300)],
                    "reminder": [(800, 500), (600, 300)],
                    "medicine": [(1000, 300), (800, 200), (1000, 300)]
                }

                pattern = sound_patterns.get(sound_type, sound_patterns["calm"])
                for freq, duration in pattern:
                    winsound.Beep(freq, duration)
                    time.sleep(0.1)

        except Exception as e:
            print(f"🔊 Sound error: {e}")

    def enhanced_speak(self, text, config):
        """Enhanced speech with configuration"""
        try:
            if self.tts_method == "pyttsx3":
                engine = pyttsx3.init()
                engine.setProperty('rate', config["rate"])
                engine.setProperty('volume', config["volume"])
                engine.say(text)
                engine.runAndWait()
                return True

            elif self.tts_method == "sapi":
                import win32com.client
                speaker = win32com.client.Dispatch("SAPI.SpVoice")
                speaker.Rate = config["rate"] - 180  # Convert to SAPI scale
                speaker.Volume = config["volume"] * 100
                speaker.Speak(text)
                return True

            elif self.tts_method == "powershell":
                text_escaped = text.replace('"', '`"')
                result = subprocess.run([
                    'powershell', '-Command',
                    f'Add-Type -AssemblyName System.Speech; $speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; $speak.Rate = {config["rate"] - 180}; $speak.Speak("{text_escaped}")'
                ], timeout=15, capture_output=True, shell=True)
                return result.returncode == 0

            elif self.tts_method == "none":
                print(f"💬 [TTS]: {text}")
                return True

        except Exception as e:
            print(f"❌ Enhanced speak failed: {e}")
            return False

    def fallback_speak(self, text):
        """Fallback speaking method"""
        print(f"💬 [Fallback]: {text}")
        # Simple beep to indicate speech
        try:
            winsound.Beep(500, 200)
        except:
            pass

    # ENHANCED: PROACTIVE CARE AGENT
    def proactive_care_agent(self):
        """Background agent that provides proactive care"""
        while True:
            try:
                current_time = datetime.datetime.now()
                current_hour = current_time.hour

                # Morning check-in (8 AM)
                if current_hour == 8 and current_time.minute == 0:
                    if not self.user_profile.get('morning_checkin_done', False):
                        self.speak_with_emotion("Good morning! How did you sleep? Ready for a new day?", "cheerful")
                        self.user_profile['morning_checkin_done'] = True
                        self.save_user_profile()

                # Evening check-in (7 PM)
                elif current_hour == 19 and current_time.minute == 0:
                    if not self.user_profile.get('evening_checkin_done', False):
                        self.speak_with_emotion(
                            "Good evening! How was your day? Don't forget to take your evening medications.",
                            "comforting")
                        self.user_profile['evening_checkin_done'] = False  # Reset for next day
                        self.save_user_profile()

                # Hydration reminders (every 2 hours from 8 AM to 8 PM)
                if 8 <= current_hour <= 20 and current_time.minute == 0 and current_hour % 2 == 0:
                    self.speak_with_emotion("Remember to drink some water to stay hydrated!", "calm")

                time.sleep(60)  # Check every minute

            except Exception as e:
                print(f"❌ Proactive agent error: {e}")
                time.sleep(300)  # Wait 5 minutes on error

    def health_insights_agent(self):
        """Generate health insights from activity data"""
        while True:
            try:
                if self.activity_tracker:
                    # Generate daily insights at 9 PM
                    current_time = datetime.datetime.now()
                    if current_time.hour == 21 and current_time.minute == 0:
                        insight = self.generate_daily_insight()
                        if insight:
                            self.daily_insights.append(insight)
                            self.speak_with_emotion(f"Daily health insight: {insight}", "calm")

                time.sleep(60)  # Check every minute
            except Exception as e:
                print(f"❌ Health insights error: {e}")
                time.sleep(300)

    def generate_daily_insight(self):
        """Generate daily health insights"""
        if not self.activity_tracker:
            return None

        try:
            # Simple insight generation based on activity
            activities_today = self.activity_tracker.get_todays_activities()

            if len(activities_today) < 3:
                return "You've been less active today. Maybe try a short walk tomorrow?"
            elif len(activities_today) >= 5:
                return "Great activity level today! Keep up the good work."
            else:
                return "Good activity balance today. Remember to rest well tonight."

        except:
            return None

    # ENHANCED: SMARTER REMINDER SYSTEM
    def enhanced_reminder_checker(self):
        """Enhanced reminder checking with smart features"""
        while True:
            try:
                current_time = datetime.datetime.now().strftime("%H:%M")
                current_datetime = datetime.datetime.now()

                for reminder_id, reminder in list(self.reminders.items()):
                    if not reminder.get('triggered', False) and reminder['time'] == current_time:
                        print(f"🔔 Enhanced reminder: {reminder['text']}")

                        # Smart reminder triggering
                        threading.Thread(
                            target=self.enhanced_trigger_reminder,
                            args=(reminder,),
                            daemon=True
                        ).start()

                # Check for smart schedules
                self.check_smart_schedules(current_datetime)

                time.sleep(10)  # Check every 10 seconds

            except Exception as e:
                print(f"❌ Enhanced reminder error: {e}")
                time.sleep(30)

    def enhanced_trigger_reminder(self, reminder):
        """Enhanced reminder triggering with better interaction"""
        reminder_type = reminder.get('type', 'general')
        reminder_text = reminder['text']

        # Convert to 12-hour format
        time_str = reminder['time']
        hour = int(time_str[:2])
        minute = int(time_str[3:])
        period = "AM" if hour < 12 else "PM"
        if hour > 12:
            hour -= 12
        elif hour == 0:
            hour = 12
        speak_time = f"{hour}:{minute:02d} {period}"

        # Enhanced reminder messages
        if reminder_type == 'medicine':
            message = f"Medicine time! It's {speak_time}. Time to {reminder_text}. This is important for your health."
            emotion = "urgent"
        else:
            message = f"Reminder: It's {speak_time}. Time to {reminder_text}."
            emotion = "calm"

        print(f"🔊 ENHANCED REMINDER: {message}")

        # Play enhanced alarm
        self.play_enhanced_sound(reminder_type)
        time.sleep(1)

        # Speak with appropriate emotion
        self.speak_with_emotion(message, emotion, play_sound=False)

        # Mark as completed and track
        reminder['triggered'] = True
        reminder['completed_at'] = datetime.datetime.now().isoformat()

        # Track medicine adherence
        if reminder_type == 'medicine' and self.activity_tracker:
            self.activity_tracker.record_medicine_taken(reminder_text)

        self.save_reminders()
        print("✅ Enhanced reminder completed")

    # ENHANCED: USER PROFILE AND MEMORY
    def load_user_profile(self):
        """Load user profile with preferences"""
        try:
            if os.path.exists('user_profile.json'):
                with open('user_profile.json', 'r') as f:
                    return json.load(f)
            else:
                # Default profile
                return {
                    'name': 'Friend',
                    'preferences': {
                        'voice_speed': 'normal',
                        'reminder_style': 'detailed',
                        'checkins_enabled': True
                    },
                    'medical_conditions': [],
                    'emergency_contacts': []
                }
        except:
            return {'name': 'Friend', 'preferences': {}}

    def save_user_profile(self):
        """Save user profile"""
        try:
            with open('user_profile.json', 'w') as f:
                json.dump(self.user_profile, f, indent=2)
        except Exception as e:
            print(f"❌ Profile save error: {e}")

    def load_smart_schedules(self):
        """Load smart schedules"""
        try:
            if os.path.exists('smart_schedules.json'):
                with open('smart_schedules.json', 'r') as f:
                    self.smart_reminders = json.load(f)
        except:
            self.smart_reminders = {'medication_schedule': [], 'daily_routines': [], 'appointments': []}

    def save_smart_schedules(self):
        """Save smart schedules"""
        try:
            with open('smart_schedules.json', 'w') as f:
                json.dump(self.smart_reminders, f, indent=2)
        except Exception as e:
            print(f"❌ Schedule save error: {e}")

    def check_smart_schedules(self, current_datetime):
        """Check smart schedules for proactive reminders"""
        # Could implement recurring medication schedules, daily routines, etc.
        pass

    def handle_emergency_voice(self, command):
        if "call brother" in command:
            self.emergency_alerts.make_emergency_call("brother", "VOICE_REQUEST", "User asked for help")
            return True
        elif "call sister" in command:
            self.emergency_alerts.make_emergency_call("sister", "VOICE_REQUEST", "User asked for help")
            return True
        elif "emergency" in command:
            self.emergency_alerts.trigger_full_alert("VOICE_EMERGENCY", "User said emergency")
            return True
        return False

    # ENHANCED: CONVERSATION AND CONTEXT
    def handle_enhanced_command(self, command):
        """Enhanced command handling with context awareness"""
        if self.handle_emergency_voice(command):
            return True

        if not command:
            self.speak_with_emotion("I didn't hear anything. Please try again.", "calm")
            return True

        command = command.lower()
        print(f"🔍 ENHANCED COMMAND: '{command}'")

        # Store conversation context
        self.conversation_context.append(('user', command))
        if len(self.conversation_context) > 10:  # Keep last 10 exchanges
            self.conversation_context.pop(0)

        # ENHANCED: Activity tracking integration
        if self.activity_tracker:
            activity_result = self.activity_tracker.process_voice_command(command)
            if activity_result and activity_result != 'unknown':
                return self.handle_activity_command(activity_result, command)

        # ENHANCED: Smart conversation
        if self.handle_smart_conversation(command):
            return True

        # Enhanced reminder detection
        if any(word in command for word in ["remind", "reminder", "alarm", "schedule"]):
            return self.process_enhanced_reminder_command(command)

        # Enhanced information queries
        if self.handle_enhanced_queries(command):
            return True

        # Greetings with context
        if any(word in command for word in ["hello", "hi", "hey", "good morning", "good afternoon"]):
            greeting = self.generate_contextual_greeting()
            self.speak_with_emotion(greeting, "cheerful")
            return True

        # Exit commands
        if any(word in command for word in ["done", "exit", "stop", "bye", "sleep", "thank you"]):
            farewell = self.generate_contextual_farewell()
            self.speak_with_emotion(farewell, "comforting")
            return False

        # Default response with suggestions
        self.speak_with_emotion(
            "I can help you set reminders, check your health summary, tell you the time, or just chat. What would you like to do?",
            "calm"
        )
        return True

    def handle_smart_conversation(self, command):
        """Handle natural conversation with context"""
        # Simple conversation patterns
        conversation_patterns = {
            r".*how are you.*": "I'm doing well, thank you for asking! How are you feeling today?",
            r".*your name.*": "I'm Monica, your enhanced care companion!",
            r".*what can you do.*": "I can set reminders, track your activities, provide health insights, tell time, and keep you company!",
            r".*I feel (.*)": self.respond_to_feeling,
            r".*I am (.*)": self.respond_to_feeling,
        }

        for pattern, response in conversation_patterns.items():
            if re.search(pattern, command, re.IGNORECASE):
                if callable(response):
                    response_text = response(command)
                else:
                    response_text = response

                self.speak_with_emotion(response_text, "calm")
                return True
        return False

    def respond_to_feeling(self, command):
        """Respond to feelings and emotions"""
        feelings = {
            'tired': "I understand feeling tired. Maybe rest for a bit?",
            'happy': "That's wonderful to hear! What's making you happy today?",
            'sad': "I'm sorry you're feeling sad. Would you like to talk about it?",
            'lonely': "I'm here with you! Would you like me to remind you to call a friend or family member?",
            'good': "Great to hear you're feeling good!",
            'okay': "Okay is better than not okay! Is there anything I can do to help?"
        }

        for feeling, response in feelings.items():
            if feeling in command:
                return response

        return "Thank you for sharing how you're feeling."

    def generate_contextual_greeting(self):
        """Generate contextual greetings based on time and previous interactions"""
        current_hour = datetime.datetime.now().hour

        if current_hour < 12:
            base_greeting = "Good morning"
        elif current_hour < 18:
            base_greeting = "Good afternoon"
        else:
            base_greeting = "Good evening"

        name = self.user_profile.get('name', 'there')

        # Check if we have recent context
        if len(self.conversation_context) > 0:
            last_interaction = self.conversation_context[-1][0]
            if 'reminder' in last_interaction.lower():
                return f"{base_greeting} {name}! Ready to continue with your reminders?"

        return f"{base_greeting} {name}! How can I help you today?"

    def generate_contextual_farewell(self):
        """Generate contextual farewells"""
        current_hour = datetime.datetime.now().hour

        if current_hour < 18:
            return "Okay, going to sleep. Have a wonderful day! Say 'Monica' when you need me."
        else:
            return "Okay, going to sleep. Rest well and I'll see you tomorrow! Say 'Monica' when you need me."

    def handle_activity_command(self, activity_result, original_command):
        """Enhanced activity command handling"""
        if activity_result == 'summary':
            summary = self.activity_tracker.get_voice_summary()
            self.speak_with_emotion(summary, "calm")
            return True

        elif activity_result == 'mood_check':
            self.speak_with_emotion("How are you feeling right now? You can say happy, tired, good, okay, or sad.",
                                    "comforting")
            response = self.listen_elder_friendly()
            if response:
                self.activity_tracker.process_voice_command(response)
                self.speak_with_emotion("Thank you for sharing how you feel!", "cheerful")
            return True

        elif activity_result == 'weekly_report':
            report = self.activity_tracker.generate_weekly_report()
            print("📊 Weekly Report:\n", report)
            self.speak_with_emotion("I've generated your weekly report in the console. You're doing great!", "cheerful")
            return True

        elif activity_result is True:
            self.speak_with_emotion("Noted! I've updated your activity record.", "calm")
            return True

        return False

    def handle_enhanced_queries(self, command):
        """Handle enhanced information queries"""
        # Time queries
        if any(word in command for word in ["time", "what time"]):
            current_time = datetime.datetime.now().strftime("%I:%M %p")
            self.speak_with_emotion(f"It's currently {current_time}", "calm")
            return True

        # Date queries
        if any(word in command for word in ["date", "today", "what day"]):
            current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
            self.speak_with_emotion(f"Today is {current_date}", "calm")
            return True

        # Weather queries (placeholder for future integration)
        if "weather" in command:
            self.speak_with_emotion("I don't have weather access yet, but that's a great feature to add!", "cheerful")
            return True

        return False

    def process_enhanced_reminder_command(self, command):
        """Enhanced reminder command processing"""
        print(f"🔍 ENHANCED REMINDER PROCESSING: '{command}'")

        reminder_text, time_str, is_medicine = self.extract_reminder_info(command)

        # Handle special commands
        if reminder_text == "LIST_REMINDERS":
            self.enhanced_list_reminders()
            return True
        elif reminder_text == "GET_TIME":
            current_time = datetime.datetime.now().strftime("%I:%M %p")
            self.speak_with_emotion(f"It's {current_time}", "calm")
            return True
        elif reminder_text == "GET_DATE":
            current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
            self.speak_with_emotion(f"Today is {current_date}", "calm")
            return True

        # Enhanced reminder creation
        if not reminder_text and not time_str:
            self.speak_with_emotion(
                "I'd love to set a reminder for you! Please say something like: 'Remind me to take medicine at 3 PM' or 'Set a reminder for my walk at 2:30'",
                "calm"
            )
            return False

        success = self.create_enhanced_reminder(reminder_text, time_str, is_medicine, command)
        if success:
            self.speak_with_emotion("Reminder set! Is there anything else I can help with?", "cheerful")
        return success

    def create_enhanced_reminder(self, reminder_text, time_str, is_medicine=False, original_command=""):
        """Enhanced reminder creation with better feedback"""
        # Handle clarification needs
        if reminder_text == "NEEDS_CLARIFICATION":
            self.speak_with_emotion(f"I understand you want a reminder at {time_str}. What should I remind you about?",
                                    "calm")
            reminder_response = self.listen_elder_friendly()
            if reminder_response:
                reminder_text = reminder_response
            else:
                self.speak_with_emotion("I didn't hear what the reminder should be for. Let's try again later.",
                                        "comforting")
                return False

        if not reminder_text:
            self.speak_with_emotion("What should I remind you about?", "calm")
            reminder_text = self.listen_elder_friendly()
            if not reminder_text:
                return False

        parsed_time = self.parse_time_intelligent(time_str, original_command)
        if not parsed_time:
            self.speak_with_emotion("I couldn't understand the time. Please say something like '3 PM' or '2:30'.",
                                    "calm")
            return False

        # Create enhanced reminder
        reminder_id = f"reminder_{int(time.time())}_{random.randint(1000, 9999)}"
        self.reminders[reminder_id] = {
            'text': reminder_text,
            'time': parsed_time,
            'type': 'medicine' if is_medicine else 'general',
            'created': datetime.datetime.now().isoformat(),
            'triggered': False,
            'priority': 'high' if is_medicine else 'medium'
        }

        self.save_reminders()

        # Enhanced confirmation
        hour = int(parsed_time[:2])
        minute = int(parsed_time[3:])
        period = "AM" if hour < 12 else "PM"
        if hour > 12:
            hour -= 12
        elif hour == 0:
            hour = 12
        speak_time = f"{hour}:{minute:02d} {period}"

        # Activity tracking for medicine
        if is_medicine and self.activity_tracker:
            self.activity_tracker.record_medicine_taken(reminder_text)

        # Enhanced confirmation message
        if is_medicine:
            message = f"✅ Medicine reminder confirmed for {speak_time}. I'll make sure you remember to {reminder_text}."
            emotion = "urgent"
        else:
            message = f"✅ Reminder set for {speak_time}. I'll remind you to {reminder_text}."
            emotion = "cheerful"

        self.speak_with_emotion(message, emotion)
        return True

    def enhanced_list_reminders(self):
        """Enhanced reminder listing"""
        active_reminders = [r for r in self.reminders.values() if not r.get('triggered', False)]

        if not active_reminders:
            self.speak_with_emotion("You have no active reminders set. Would you like to create one?", "calm")
            return

        if len(active_reminders) == 1:
            self.speak_with_emotion("You have 1 active reminder:", "calm")
        else:
            self.speak_with_emotion(f"You have {len(active_reminders)} active reminders:", "calm")

        for i, reminder in enumerate(active_reminders, 1):
            time_str = reminder['time']
            hour = int(time_str[:2])
            minute = int(time_str[3:])
            period = "AM" if hour < 12 else "PM"
            if hour > 12:
                hour -= 12
            elif hour == 0:
                hour = 12
            speak_time = f"{hour}:{minute:02d} {period}"

            if reminder.get('type') == 'medicine':
                self.speak_with_emotion(f"Medicine at {speak_time}: {reminder['text']}", "urgent")
            else:
                self.speak_with_emotion(f"Reminder {i} at {speak_time}: {reminder['text']}", "calm")

            time.sleep(1)  # Pause between reminders

    def listen_elder_friendly(self, timeout=12):
        """Enhanced listening with better feedback"""
        if not self.microphone:
            self.initialize_microphone()

        try:
            with self.microphone as source:
                print("🎤 Enhanced listening... (speak clearly)")
                # Play listening sound
                self.play_enhanced_sound("calm")
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=12)

            command = self.recognizer.recognize_google(audio).lower()
            print(f"👤 You: {command}")
            return command

        except sr.WaitTimeoutError:
            print("⏰ Listening timeout")
            self.speak_with_emotion("I didn't hear anything. Please try again.", "calm")
            return None
        except sr.UnknownValueError:
            print("❌ Could not understand speech")
            self.speak_with_emotion("I couldn't understand that. Could you please repeat?", "calm")
            return None
        except Exception as e:
            print(f"🎤 Enhanced listening error: {e}")
            self.speak_with_emotion("There was a listening error. Let's try again.", "comforting")
            return None

    def initialize_microphone(self):
        """Enhanced microphone initialization"""
        if self.microphone is None:
            try:
                self.microphone = sr.Microphone()
                print("🎤 Enhanced microphone initialized")
                # Better calibration for elder speech
                with self.microphone as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=2)
                print("✅ Enhanced audio calibration complete")
            except Exception as e:
                print(f"❌ Enhanced microphone initialization failed: {e}")

    def active_session(self):
        """Enhanced active session"""
        self.is_active = True
        self.speak_with_emotion("Hello! I'm Monica, your enhanced care companion. How can I help you today?",
                                "cheerful")

        session_active = True
        while session_active and self.is_active:
            command = self.listen_elder_friendly(timeout=15)
            if command:
                should_continue = self.handle_enhanced_command(command)
                if not should_continue:
                    session_active = False
                    self.is_active = False
            else:
                self.speak_with_emotion("I didn't hear anything. Say 'done' if you're finished, or try speaking again.",
                                        "calm")

        self.is_active = False
        print("💤 Enhanced sleep mode activated")

    def run(self):
        """Enhanced main system loop"""
        print("\n" + "=" * 60)
        print("🎯 MONICA ENHANCED - AI Elder Care Companion")
        print("=" * 60)
        print("🦻 Say 'Monica' to activate")
        print("⏰ Smart reminders & proactive care")
        print("💊 Medicine tracking & health insights")
        print("😊 Emotional intelligence & companionship")
        print("📊 Enhanced activity monitoring")
        print("🔊 Multi-emotion voice system")
        print("=" * 60)

        try:
            while self.is_listening:
                if self.wait_for_wake_word():
                    self.active_session()
        except KeyboardInterrupt:
            print("\n👋 Shutting down Enhanced Monica...")
            self.is_listening = False
        except Exception as e:
            print(f"❌ Enhanced system error: {e}")
            self.speak_with_emotion("System error occurred. Restarting enhanced services...", "urgent")
            time.sleep(2)


if __name__ == "__main__":
    print("🚀 Starting Monica Enhanced - Next Level Voice Assistant...")

    # Enhanced package checking
    try:
        import win32com.client
    except ImportError:
        print("⚠️ Note: pywin32 not installed. Some voice features may be limited.")

    # Create and run enhanced assistant
    assistant = MonicaEnhanced()

    try:
        assistant.run()
    except Exception as e:
        print(f"❌ Enhanced system failed: {e}")
        print("💡 Try: pip install pyttsx3 pywin32 pyaudio speechrecognition pygame")