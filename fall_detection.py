# improved_elder_care.py - Enhanced Fall Detection System
import cv2
import numpy as np
import mediapipe as mp
import time
import threading
import json
import os
import winsound
from collections import deque
import datetime
import logging
from typing import Dict, List, Optional, Tuple
import pygame
from pygame import mixer
import warnings
import math
from emergency_alerts import EmergencyAlerts

# ADD THIS IMPORT
try:
    from phase3 import MonicaActivityTracker
except ImportError:
    MonicaActivityTracker = None

warnings.filterwarnings('ignore')


class ImprovedElderCareSystem:
    def __init__(self):
        # Enhanced Configuration
        self.config = self.load_enhanced_config()

        # Multi-modal Monitoring
        self.camera_enabled = True
        self.audio_monitoring = True

        # ADD EMERGENCY ALERTS
        self.emergency_alerts = EmergencyAlerts()

        # ADD ACTIVITY TRACKER
        if MonicaActivityTracker:
            self.activity_tracker = MonicaActivityTracker()
            print("✅ Activity Tracker Integrated with Fall Detection")
        else:
            self.activity_tracker = None
            print("⚠️ Activity Tracker Not Available")

        # Enhanced Real-time State Tracking
        self.real_time_state = {
            'posture': 'unknown',
            'activity_level': 'low',
            'risk_score': 0.0,
            'last_movement': time.time(),
            'unusual_behavior_detected': False,
            'last_emergency_time': 0,
            'emergency_cooldown': 30,
            'pose_detection_fail_count': 0,
            'posture_history': deque(maxlen=15),
            'last_posture_change_time': time.time(),
            'stable_posture_count': 0,
            'landmark_history': deque(maxlen=10),
            'velocity_history': deque(maxlen=5),
            'fall_confirmation_frames': 0,
            'last_standing_time': time.time(),
            'center_of_mass_history': deque(maxlen=8)
        }

        # Multi-threaded Processing
        self.processing_threads = []
        self.is_running = True
        self.previous_frame = None
        self.frame_count = 0
        self.last_pose_detection_time = time.time()

        # Fall Detection State
        self.fall_detection_state = {
            'potential_fall_detected': False,
            'fall_start_time': 0,
            'pre_fall_posture': None,
            'fall_confidence': 0.0,
            'confirmation_count': 0
        }

        # Advanced Logging
        self.setup_advanced_logging()

        # MediaPipe & AI Models
        self.setup_ai_models()

        # Audio System
        self.setup_audio_system()

        print("🤖 IMPROVED ELDER CARE AI SYSTEM - ENHANCED FALL DETECTION")
        print("📊 Multi-modal Monitoring: ACTIVE")
        print("🧠 Enhanced Fall Detection: ACTIVE")
        print("🚨 Smart Emergency Response: ACTIVE")

        self.log_event("system_start", "Improved AI Elder Care System Activated")

    def load_enhanced_config(self) -> Dict:
        """Load enhanced configuration with balanced thresholds"""
        return {
            'ai_parameters': {
                'fall_confidence_threshold': 0.65,
                'movement_stagnation_timeout': 300,
                'emergency_cooldown': 30,
                'min_pose_confidence': 0.3,
                'rapid_posture_change_threshold': 2.0,
                'lying_down_risk_time': 45,
                'stable_posture_frames': 3,
                'hand_gesture_confidence': 0.8,
                'velocity_threshold': 0.18,
                'fall_confirmation_frames': 3,
                'center_of_mass_threshold': 0.15
            },
            'alert_escalation': {
                'level_1': {'delay': 15, 'channels': ['audio']},
                'level_2': {'delay': 30, 'channels': ['audio']},  # Email removed
                'level_3': {'delay': 60, 'channels': ['audio']}   # Email & SMS removed
            }
        }

    def setup_advanced_logging(self):
        """Setup comprehensive logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'improved_elder_care_{datetime.datetime.now().strftime("%Y-%m-%d")}.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('ImprovedElderCare')

    def setup_ai_models(self):
        """Initialize AI models with enhanced parameters"""
        try:
            self.pose_detector = mp.solutions.pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                smooth_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.4
            )

            self.face_detector = mp.solutions.face_detection.FaceDetection(
                model_selection=0,
                min_detection_confidence=0.6
            )

            self.hand_detector = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=2,
                model_complexity=0,
                min_detection_confidence=0.6,
                min_tracking_confidence=0.5
            )

            # Enhanced Camera setup
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                for i in range(1, 4):
                    self.camera = cv2.VideoCapture(i)
                    if self.camera.isOpened():
                        print(f"📷 Camera found at index {i}")
                        break

            if not self.camera.isOpened():
                print("❌ No camera found!")
                self.camera_enabled = False
                return

            # Optimized camera settings
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.camera.set(cv2.CAP_PROP_FPS, 20)

            print("✅ Enhanced camera initialized successfully")

        except Exception as e:
            print(f"❌ AI model setup failed: {e}")
            self.camera_enabled = False

    def setup_audio_system(self):
        """Setup audio system"""
        try:
            mixer.init()
            self.alert_sounds = {
                'emergency_alert': None,
            }
        except:
            print("⚠️ Audio system initialization failed - using fallback")

    def enhance_frame_quality(self, frame):
        """Enhanced frame quality processing"""
        try:
            # Adaptive enhancement
            alpha = 1.05
            beta = 5
            enhanced = cv2.convertScaleAbs(frame, alpha=alpha, beta=beta)

            # Edge-preserving smoothing
            enhanced = cv2.bilateralFilter(enhanced, 5, 75, 75)
            return enhanced
        except:
            return frame

    def calculate_center_of_mass(self, landmarks) -> Tuple[float, float]:
        """Calculate center of mass from pose landmarks"""
        try:
            # Key body points for center of mass calculation
            key_points = [
                mp.solutions.pose.PoseLandmark.LEFT_SHOULDER,
                mp.solutions.pose.PoseLandmark.RIGHT_SHOULDER,
                mp.solutions.pose.PoseLandmark.LEFT_HIP,
                mp.solutions.pose.PoseLandmark.RIGHT_HIP,
                mp.solutions.pose.PoseLandmark.LEFT_KNEE,
                mp.solutions.pose.PoseLandmark.RIGHT_KNEE
            ]

            x_coords = []
            y_coords = []

            for point in key_points:
                if landmarks[point].visibility > 0.5:
                    x_coords.append(landmarks[point].x)
                    y_coords.append(landmarks[point].y)

            if len(x_coords) > 0:
                center_x = sum(x_coords) / len(x_coords)
                center_y = sum(y_coords) / len(y_coords)
                return center_x, center_y

            return 0.5, 0.5
        except:
            return 0.5, 0.5

    def calculate_velocity(self, current_landmarks, previous_landmarks) -> float:
        """Calculate velocity of key body points"""
        try:
            if not previous_landmarks:
                return 0.0

            # Calculate velocity for key points
            key_points = [
                mp.solutions.pose.PoseLandmark.NOSE,
                mp.solutions.pose.PoseLandmark.LEFT_SHOULDER,
                mp.solutions.pose.PoseLandmark.RIGHT_SHOULDER,
                mp.solutions.pose.PoseLandmark.LEFT_HIP,
                mp.solutions.pose.PoseLandmark.RIGHT_HIP
            ]

            total_velocity = 0.0
            valid_points = 0

            for point in key_points:
                if (current_landmarks[point].visibility > 0.5 and
                        previous_landmarks[point].visibility > 0.5):
                    dx = current_landmarks[point].x - previous_landmarks[point].x
                    dy = current_landmarks[point].y - previous_landmarks[point].y
                    velocity = math.sqrt(dx * dx + dy * dy)
                    total_velocity += velocity
                    valid_points += 1

            return total_velocity / valid_points if valid_points > 0 else 0.0
        except:
            return 0.0

    def enhanced_posture_analysis(self, landmarks) -> Dict:
        """Enhanced posture analysis with multiple metrics"""
        try:
            # Get key landmarks
            nose = landmarks[mp.solutions.pose.PoseLandmark.NOSE]
            left_shoulder = landmarks[mp.solutions.pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip = landmarks[mp.solutions.pose.PoseLandmark.LEFT_HIP]
            right_hip = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_HIP]
            left_knee = landmarks[mp.solutions.pose.PoseLandmark.LEFT_KNEE]
            right_knee = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_KNEE]
            left_ankle = landmarks[mp.solutions.pose.PoseLandmark.LEFT_ANKLE]
            right_ankle = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_ANKLE]

            # Calculate averages
            shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
            hip_y = (left_hip.y + right_hip.y) / 2
            knee_y = (left_knee.y + right_knee.y) / 2
            ankle_y = (left_ankle.y + right_ankle.y) / 2

            # Calculate body ratios and angles
            torso_length = abs(shoulder_y - hip_y)
            thigh_length = abs(hip_y - knee_y)
            shin_length = abs(knee_y - ankle_y)

            # Body angle calculation
            body_angle = math.atan2(hip_y - shoulder_y, 0.1) * 180 / math.pi

            # Enhanced posture classification
            posture_confidence = 0.8

            # Lying down detection - more sensitive for fall detection
            if (torso_length < 0.15 and thigh_length < 0.18 and
                    shoulder_y > 0.5 and abs(body_angle) < 40):
                posture = "lying_down"
                posture_confidence = 0.9

            # Standing detection
            elif (torso_length > 0.12 and thigh_length > 0.10 and
                  shoulder_y < 0.6 and abs(body_angle) > 50):
                if torso_length > 0.18:
                    posture = "standing_erect"
                else:
                    posture = "standing_relaxed"
                posture_confidence = 0.85

            # Sitting detection
            elif (torso_length > 0.08 and shoulder_y > 0.3 and shoulder_y < 0.7 and
                  thigh_length < 0.18):
                posture = "sitting"
                posture_confidence = 0.8

            # Bending or transitional postures
            elif torso_length > 0.06:
                if shoulder_y > 0.4:
                    posture = "bending_forward"
                else:
                    posture = "standing_bending"
                posture_confidence = 0.7
            else:
                posture = "transitional"
                posture_confidence = 0.5

            return {
                'posture': posture,
                'confidence': posture_confidence,
                'torso_length': torso_length,
                'body_angle': body_angle,
                'shoulder_y': shoulder_y,
                'hip_y': hip_y
            }

        except Exception as e:
            print(f"❌ Enhanced posture analysis error: {e}")
            return {
                'posture': 'unknown',
                'confidence': 0.0,
                'torso_length': 0.0,
                'body_angle': 0.0,
                'shoulder_y': 0.5,
                'hip_y': 0.5
            }

    def enhanced_fall_detection(self, landmarks, posture_data) -> Dict:
        """Enhanced fall detection with multiple analysis methods"""
        try:
            current_time = time.time()
            current_posture = posture_data['posture']

            # Store landmark history for velocity calculation
            self.real_time_state['landmark_history'].append(landmarks)

            # Calculate center of mass and store history
            center_x, center_y = self.calculate_center_of_mass(landmarks)
            self.real_time_state['center_of_mass_history'].append((center_x, center_y, current_time))

            # Calculate velocity if we have previous landmarks
            velocity = 0.0
            if len(self.real_time_state['landmark_history']) > 1:
                velocity = self.calculate_velocity(
                    landmarks,
                    self.real_time_state['landmark_history'][-2]
                )
                self.real_time_state['velocity_history'].append(velocity)

            # Store posture history
            self.real_time_state['posture_history'].append(current_posture)

            # Initialize fall detection result
            fall_result = {
                'fall_detected': False,
                'fall_type': 'none',
                'confidence': 0.0,
                'velocity': velocity,
                'center_of_mass': (center_x, center_y)
            }

            # Ensure we have enough history
            if len(self.real_time_state['posture_history']) < 3:
                return fall_result

            # Get recent postures and velocities
            recent_postures = list(self.real_time_state['posture_history'])
            recent_velocities = list(self.real_time_state['velocity_history'])

            # Method 1: Rapid posture change detection
            standing_postures = ['standing_erect', 'standing_relaxed', 'standing_bending']
            lying_postures = ['lying_down']

            # Check for rapid transition from standing to lying
            if (len(recent_postures) >= 4 and
                    any(p in standing_postures for p in recent_postures[-4:-1]) and
                    recent_postures[-1] in lying_postures):

                time_diff = current_time - self.real_time_state['last_posture_change_time']
                if time_diff < 5.0:
                    fall_result['fall_detected'] = True
                    fall_result['fall_type'] = 'rapid_transition'
                    fall_result['confidence'] = 0.85
                    print(f"🚨 FALL DETECTED: Rapid transition (Standing→Lying in {time_diff:.1f}s)")

            # Method 2: High velocity detection
            if len(recent_velocities) >= 2:
                max_recent_velocity = max(recent_velocities[-2:])
                velocity_threshold = self.config['ai_parameters']['velocity_threshold']
                if max_recent_velocity > velocity_threshold:
                    if current_posture in lying_postures:
                        fall_result['fall_detected'] = True
                        fall_result['fall_type'] = 'high_velocity'
                        fall_result['confidence'] = min(0.95, 0.6 + max_recent_velocity * 2)
                        print(f"🚨 FALL DETECTED: High velocity ({max_recent_velocity:.3f}) ending in lying position")

            # Method 3: Center of mass analysis
            if len(self.real_time_state['center_of_mass_history']) >= 3:
                com_history = list(self.real_time_state['center_of_mass_history'])

                # Calculate center of mass movement
                com_displacement = 0.0
                for i in range(1, len(com_history)):
                    dx = com_history[i][0] - com_history[i - 1][0]
                    dy = com_history[i][1] - com_history[i - 1][1]
                    com_displacement += math.sqrt(dx * dx + dy * dy)

                # Rapid center of mass change + lying position
                com_threshold = self.config['ai_parameters']['center_of_mass_threshold']
                if (com_displacement > com_threshold and
                        current_posture in lying_postures):
                    fall_result['fall_detected'] = True
                    fall_result['fall_type'] = 'center_of_mass_shift'
                    fall_result['confidence'] = 0.80
                    print(f"🚨 FALL DETECTED: Rapid center of mass shift ({com_displacement:.3f})")

            # Method 4: Body angle analysis
            if posture_data.get('body_angle') is not None:
                body_angle = abs(posture_data['body_angle'])

                # Sudden change to horizontal position
                if (body_angle < 25 and
                        posture_data['shoulder_y'] > 0.5 and
                        any(p in standing_postures for p in recent_postures[-2:])):
                    fall_result['fall_detected'] = True
                    fall_result['fall_type'] = 'horizontal_position'
                    fall_result['confidence'] = 0.75
                    print(f"🚨 FALL DETECTED: Sudden horizontal position (angle: {body_angle:.1f}°)")

            # Fall confirmation system
            if fall_result['fall_detected']:
                if not self.fall_detection_state['potential_fall_detected']:
                    # First detection
                    self.fall_detection_state['potential_fall_detected'] = True
                    self.fall_detection_state['fall_start_time'] = current_time
                    self.fall_detection_state['pre_fall_posture'] = recent_postures[-2] if len(
                        recent_postures) >= 2 else 'unknown'
                    self.fall_detection_state['confirmation_count'] = 1
                    self.fall_detection_state['fall_confidence'] = fall_result['confidence']
                else:
                    # Subsequent detections - increase confidence
                    self.fall_detection_state['confirmation_count'] += 1
                    self.fall_detection_state['fall_confidence'] = max(
                        self.fall_detection_state['fall_confidence'],
                        fall_result['confidence']
                    )

                # Require confirmations
                required_confirmations = self.config['ai_parameters']['fall_confirmation_frames']
                if self.fall_detection_state['confirmation_count'] >= required_confirmations:
                    # FINAL FALL CONFIRMATION - TRIGGER ALARM
                    fall_result['confidence'] = self.fall_detection_state['fall_confidence']
                    print(f"🎯 FALL CONFIRMED! Total confidence: {fall_result['confidence']:.2f}")

                    # IMMEDIATELY TRIGGER EMERGENCY FOR CONFIRMED FALLS
                    self.trigger_immediate_fall_alarm(fall_result)

                    return fall_result
                else:
                    # Not enough confirmations yet
                    fall_result['fall_detected'] = False
                    fall_result['confidence'] = 0.0
                    print(
                        f"⏳ Fall confirming... ({self.fall_detection_state['confirmation_count']}/{required_confirmations})")

            else:
                # Reset fall detection state if no fall detected
                if self.fall_detection_state['potential_fall_detected']:
                    time_since_start = current_time - self.fall_detection_state['fall_start_time']
                    if time_since_start > 8.0:
                        self.fall_detection_state['potential_fall_detected'] = False
                        self.fall_detection_state['confirmation_count'] = 0
                        print("🔄 Fall detection state reset")

            # Update posture change time
            if (len(recent_postures) >= 2 and
                    recent_postures[-1] != recent_postures[-2]):
                self.real_time_state['last_posture_change_time'] = current_time

            # Track standing time
            if current_posture in standing_postures:
                self.real_time_state['last_standing_time'] = current_time

            return fall_result

        except Exception as e:
            print(f"❌ Enhanced fall detection error: {e}")
            return {
                'fall_detected': False,
                'fall_type': 'error',
                'confidence': 0.0,
                'velocity': 0.0,
                'center_of_mass': (0.5, 0.5)
            }

    def trigger_immediate_fall_alarm(self, fall_data: Dict):
        """Immediately trigger alarm when fall is confirmed"""
        print("🚨 IMMEDIATE FALL ALARM TRIGGERED!")

        # ADD ACTIVITY TRACKING FOR FALLS
        if self.activity_tracker:
            self.activity_tracker.record_fall_incident()

        # Use the new emergency alerts system
        self.emergency_alerts.trigger_full_alert(
            "FALL_DETECTED",
            f"Fall detected with {fall_data.get('confidence', 0):.2f} confidence"
        )

        # Play emergency alarm
        self.play_enhanced_emergency_alarm("IMMEDIATE_EMERGENCY")

        # Update emergency time to prevent immediate retrigger
        self.real_time_state['last_emergency_time'] = time.time()

    def detect_pose_landmarks(self, frame) -> Dict:
        """Enhanced pose detection with fall analysis"""
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.pose_detector.process(rgb_frame)

            if results.pose_landmarks:
                landmarks = results.pose_landmarks.landmark
                self.real_time_state['pose_detection_fail_count'] = 0
                self.last_pose_detection_time = time.time()

                # Enhanced pose analysis
                posture_data = self.enhanced_posture_analysis(landmarks)
                balance = self.analyze_balance_stability(landmarks)
                movement_quality = self.analyze_movement_quality(landmarks)

                # Enhanced fall detection
                fall_data = self.enhanced_fall_detection(landmarks, posture_data)

                # ADD ACTIVITY TRACKING
                if self.activity_tracker:
                    self.activity_tracker.update_auto_activity({
                        'posture': posture_data['posture'],
                        'velocity': fall_data['velocity'],
                        'fall_detected': fall_data['fall_detected']
                    })

                # Draw pose landmarks
                mp.solutions.drawing_utils.draw_landmarks(
                    frame, results.pose_landmarks, mp.solutions.pose.POSE_CONNECTIONS,
                    mp.solutions.drawing_styles.get_default_pose_landmarks_style()
                )

                return {
                    'posture': posture_data['posture'],
                    'posture_confidence': posture_data['confidence'],
                    'balance_score': balance,
                    'movement_quality': movement_quality,
                    'landmarks': landmarks,
                    'confidence': 0.9,
                    'detected': True,
                    'fall_detected': fall_data['fall_detected'],
                    'fall_type': fall_data['fall_type'],
                    'fall_confidence': fall_data['confidence'],
                    'velocity': fall_data['velocity'],
                    'center_of_mass': fall_data['center_of_mass']
                }
            else:
                self.real_time_state['pose_detection_fail_count'] += 1
                if self.real_time_state['pose_detection_fail_count'] > 15:
                    print("⚠️ No pose detected for 15+ frames - check camera position")

        except Exception as e:
            self.log_event("pose_detection_error", f"Enhanced pose detection failed: {e}")

        return {
            'posture': 'unknown',
            'posture_confidence': 0.0,
            'balance_score': 0.5,
            'movement_quality': 'unknown',
            'detected': False,
            'confidence': 0.0,
            'fall_detected': False,
            'fall_type': 'none',
            'fall_confidence': 0.0,
            'velocity': 0.0,
            'center_of_mass': (0.5, 0.5)
        }

    def analyze_balance_stability(self, landmarks) -> float:
        """Enhanced balance analysis"""
        try:
            left_ankle = landmarks[mp.solutions.pose.PoseLandmark.LEFT_ANKLE]
            right_ankle = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_ANKLE]
            left_knee = landmarks[mp.solutions.pose.PoseLandmark.LEFT_KNEE]
            right_knee = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_KNEE]

            # Calculate stability based on ankle and knee positions
            ankle_distance = abs(left_ankle.x - right_ankle.x)
            knee_distance = abs(left_knee.x - right_knee.x)

            # Balance score based on foot placement and knee alignment
            balance_score = min((ankle_distance + knee_distance) / 0.3, 1.0)
            return balance_score
        except:
            return 0.5

    def analyze_movement_quality(self, landmarks) -> str:
        """Analyze movement quality"""
        balance_score = self.analyze_balance_stability(landmarks)
        if balance_score > 0.7:
            return "excellent"
        elif balance_score > 0.5:
            return "good"
        elif balance_score > 0.3:
            return "fair"
        else:
            return "poor"

    def assess_comprehensive_risk(self, pose_data: Dict, face_data: Dict, hand_data: Dict, movement_data: Dict) -> Dict:
        """Enhanced comprehensive risk assessment"""
        risk_factors = []
        total_risk_score = 0.0

        # Enhanced pose validation
        if not pose_data.get('detected', False) or pose_data.get('confidence', 0) < 0.4:
            return {
                'risk_score': 0.0,
                'risk_factors': ['no_pose_detected'],
                'recommended_action': "NORMAL_MONITORING",
                'timestamp': datetime.datetime.now().isoformat()
            }

        # FALL DETECTION - HIGHEST PRIORITY
        if pose_data.get('fall_detected', False):
            fall_confidence = pose_data.get('fall_confidence', 0.0)
            fall_threshold = self.config['ai_parameters']['fall_confidence_threshold']
            if fall_confidence > fall_threshold:
                risk_factors.append(('fall_detected', 0.95))
                print(f"🎯 CONFIRMED FALL - Confidence: {fall_confidence:.2f}")

        # Emergency gestures
        if (hand_data.get('emergency_gesture', 'none') != 'none' and
                hand_data.get('confidence', 0) > 0.7):
            risk_factors.append(('emergency_gesture', 0.85))

        # Enhanced posture-based risk
        if pose_data.get('posture') == 'lying_down':
            lying_time = movement_data.get('time_since_movement', 0)
            posture_confidence = pose_data.get('posture_confidence', 0.0)

            if lying_time > self.config['ai_parameters']['lying_down_risk_time'] and posture_confidence > 0.6:
                risk_factors.append(('lying_posture_extended', 0.7))
            elif posture_confidence > 0.7:
                risk_factors.append(('lying_posture', 0.4))

        # High velocity movement
        velocity = pose_data.get('velocity', 0.0)
        if velocity > 0.08:
            risk_factors.append(('high_velocity_movement', min(0.7, velocity * 5)))

        # Balance risk
        balance_score = pose_data.get('balance_score', 0.5)
        if balance_score < 0.25:
            risk_factors.append(('poor_balance', 0.6))
        elif balance_score < 0.4:
            risk_factors.append(('moderate_balance_concern', 0.4))

        # Facial distress
        if face_data.get('distress_level', 0) > 0.6:
            risk_factors.append(('facial_distress', 0.7))

        # Movement stagnation
        if movement_data.get('movement_stagnation', False):
            risk_factors.append(('movement_stagnation', 0.5))

        # Calculate risk score - FALLS GET PRIORITY
        if risk_factors:
            fall_risks = [weight for factor, weight in risk_factors if 'fall' in factor]
            other_risks = [weight for factor, weight in risk_factors if 'fall' not in factor]

            if fall_risks:
                # FALL DETECTED - high priority
                total_risk_score = max(fall_risks)
                print(f"⚠️ FALL-BASED RISK: {total_risk_score:.2f}")
            else:
                # Other risks - more conservative
                total_risk_score = min(sum(other_risks) * 0.6, 0.8)

        return {
            'risk_score': total_risk_score,
            'risk_factors': risk_factors,
            'recommended_action': self.determine_emergency_level(total_risk_score),
            'timestamp': datetime.datetime.now().isoformat()
        }

    def determine_emergency_level(self, risk_score: float) -> str:
        """Enhanced emergency level determination"""
        if risk_score >= 0.70:  # Lowered threshold
            return "IMMEDIATE_EMERGENCY"
        elif risk_score >= 0.55:
            return "HIGH_RISK_ALERT"
        elif risk_score >= 0.35:
            return "MEDIUM_RISK_WARNING"
        elif risk_score >= 0.15:
            return "LOW_RISK_MONITOR"
        else:
            return "NORMAL_MONITORING"

    def update_real_time_state(self, risk_analysis: Dict):
        """Enhanced real-time state updates"""
        current_time = time.time()

        # Update state
        self.real_time_state.update({
            'risk_score': risk_analysis['risk_score'],
            'last_risk_assessment': current_time,
            'current_emergency_level': risk_analysis['recommended_action']
        })

        # SIMPLIFIED emergency trigger - trigger for any high risk
        emergency_levels = ["IMMEDIATE_EMERGENCY", "HIGH_RISK_ALERT"]
        cooldown_passed = current_time - self.real_time_state['last_emergency_time'] > self.real_time_state[
            'emergency_cooldown']

        if (risk_analysis['recommended_action'] in emergency_levels and
                cooldown_passed and
                risk_analysis['risk_score'] > 0.55):
            self.real_time_state['last_emergency_time'] = current_time
            self.trigger_enhanced_emergency_response(risk_analysis)

    def trigger_enhanced_emergency_response(self, risk_analysis: Dict):
        """Emergency response - SIMPLIFIED TO ALWAYS TRIGGER"""
        emergency_level = risk_analysis['recommended_action']

        print(f"🚨 EMERGENCY RESPONSE TRIGGERED: {emergency_level}")
        print(f"📊 Risk Score: {risk_analysis['risk_score']:.2f}")
        print(f"📋 Risk Factors: {risk_analysis['risk_factors']}")

        self.log_event("emergency_triggered",
                       f"Level: {emergency_level}, Score: {risk_analysis['risk_score']:.2f}")

        # Enhanced alarm system
        self.play_enhanced_emergency_alarm(emergency_level)

        # Use new emergency alerts system
        self.emergency_alerts.trigger_full_alert(
            emergency_level,
            f"Risk score: {risk_analysis['risk_score']:.2f}. Factors: {[f[0] for f in risk_analysis['risk_factors']]}"
        )

    def play_enhanced_emergency_alarm(self, emergency_level: str):
        """Enhanced emergency alarm system"""
        print(f"🔊 PLAYING EMERGENCY ALARM: {emergency_level}")
        try:
            if emergency_level == "IMMEDIATE_EMERGENCY":
                # Very urgent alarm pattern
                for _ in range(3):
                    for i in range(6):
                        winsound.Beep(2000, 200)
                        time.sleep(0.05)
                    time.sleep(0.2)
            elif emergency_level == "HIGH_RISK_ALERT":
                # Alert alarm pattern
                for _ in range(3):
                    for i in range(4):
                        winsound.Beep(1500, 400)
                        time.sleep(0.1)
                    time.sleep(0.3)
            else:
                # Standard alarm
                for _ in range(3):
                    winsound.Beep(1000, 500)
                    time.sleep(0.2)
            print("✅ Alarm sound completed!")
        except Exception as e:
            print(f"❌ Alarm error: {e}")

    def create_enhanced_visualization(self, frame, pose_data, face_data, hand_data, risk_analysis):
        """Enhanced visualization with detailed fall detection info"""
        display_frame = frame.copy()
        height, width = display_frame.shape[:2]

        # Enhanced background overlay
        overlay = display_frame.copy()
        cv2.rectangle(overlay, (0, 0), (600, 300), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, display_frame, 0.3, 0, display_frame)

        # Enhanced posture information with confidence
        posture_color = (0, 255, 0)  # Green for normal
        if pose_data['posture'] == 'lying_down':
            posture_color = (0, 0, 255)  # Red for lying down
        elif pose_data['posture'] == 'unknown':
            posture_color = (255, 255, 0)  # Yellow for unknown

        posture_text = f"Posture: {pose_data['posture']} ({pose_data.get('posture_confidence', 0):.2f})"
        cv2.putText(display_frame, posture_text, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, posture_color, 2)

        # Enhanced fall detection status
        if pose_data.get('fall_detected', False):
            fall_text = f"FALL DETECTED! Type: {pose_data.get('fall_type', 'unknown')}"
            cv2.putText(display_frame, fall_text, (10, 65),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3)

            confidence_text = f"Confidence: {pose_data.get('fall_confidence', 0):.2f}"
            cv2.putText(display_frame, confidence_text, (10, 95),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        else:
            cv2.putText(display_frame, "System: ENHANCED MONITORING", (10, 65),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1)

        # Velocity and movement info
        velocity = pose_data.get('velocity', 0.0)
        velocity_color = (0, 255, 0) if velocity < 0.1 else (0, 165, 255) if velocity < 0.15 else (0, 0, 255)
        cv2.putText(display_frame, f"Velocity: {velocity:.3f}", (10, 125),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, velocity_color, 2)

        # Balance score
        balance_color = (0, 255, 0) if pose_data['balance_score'] > 0.4 else (0, 165, 255) if pose_data[
                                                                                                  'balance_score'] > 0.2 else (
            0, 0, 255)
        cv2.putText(display_frame, f"Balance: {pose_data['balance_score']:.2f}", (10, 155),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, balance_color, 2)

        # Enhanced risk assessment
        risk_color = (0, 255, 0) if risk_analysis['risk_score'] < 0.4 else (0, 165, 255) if risk_analysis[
                                                                                                'risk_score'] < 0.7 else (
            0, 0, 255)
        cv2.putText(display_frame, f"Risk Score: {risk_analysis['risk_score']:.2f}", (10, 185),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, risk_color, 2)

        # Emergency level
        cv2.putText(display_frame, f"Status: {risk_analysis['recommended_action']}", (10, 215),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, risk_color, 2)

        # Fall detection state
        if self.fall_detection_state['potential_fall_detected']:
            state_text = f"Fall State: Confirming ({self.fall_detection_state['confirmation_count']}/3)"
            cv2.putText(display_frame, state_text, (10, 245),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

        # Center of mass indicator
        center_x, center_y = pose_data.get('center_of_mass', (0.5, 0.5))
        com_x = int(center_x * width)
        com_y = int(center_y * height)
        cv2.circle(display_frame, (com_x, com_y), 8, (255, 0, 255), -1)
        cv2.putText(display_frame, "COM", (com_x - 15, com_y - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)

        # Instructions
        cv2.putText(display_frame, "Enhanced Fall Detection - Press 'q' to quit",
                    (width - 350, height - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        return display_frame

    def detect_facial_expressions(self, frame) -> Dict:
        """Detect facial expressions for distress"""
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_detector.process(rgb_frame)
            if results.detections:
                detection = results.detections[0]
                bbox = detection.location_data.relative_bounding_box
                mp.solutions.drawing_utils.draw_detection(frame, detection)
                face_center_y = bbox.ymin + bbox.height / 2
                distress_level = 0.6 if face_center_y > 0.8 else 0.0
                return {'detected': True, 'distress_level': distress_level, 'bbox': bbox}
            return {'detected': False, 'distress_level': 0.0}
        except:
            return {'detected': False, 'distress_level': 0.0}

    def detect_hand_gestures(self, frame) -> Dict:
        """Detect hand gestures for emergency signals"""
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hand_detector.process(rgb_frame)

            emergency_gesture = "none"
            confidence = 0.0

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp.solutions.drawing_utils.draw_landmarks(
                        frame, hand_landmarks, mp.solutions.hands.HAND_CONNECTIONS
                    )

                    if self.detect_hand_raise(hand_landmarks):
                        emergency_gesture = "hand_raised"
                        confidence = 0.7
                    elif self.detect_waving_gesture(hand_landmarks):
                        emergency_gesture = "waving_for_help"
                        confidence = 0.6

            return {
                'emergency_gesture': emergency_gesture,
                'confidence': confidence,
                'hands_detected': len(results.multi_hand_landmarks) if results.multi_hand_landmarks else 0
            }
        except:
            return {'emergency_gesture': 'none', 'confidence': 0.0, 'hands_detected': 0}

    def detect_hand_raise(self, hand_landmarks) -> bool:
        """Detect hand raise gesture"""
        if not hand_landmarks:
            return False
        wrist_y = hand_landmarks.landmark[0].y
        return wrist_y < 0.3

    def detect_waving_gesture(self, hand_landmarks) -> bool:
        """Detect waving gesture"""
        if not hand_landmarks:
            return False
        wrist_x = hand_landmarks.landmark[0].x
        return wrist_x < 0.3 or wrist_x > 0.7

    def analyze_movement_patterns(self, frame) -> Dict:
        """Analyze movement patterns"""
        current_time = time.time()
        movement_detected = self.detect_frame_movement(frame)
        if movement_detected:
            self.real_time_state['last_movement'] = current_time
        time_since_movement = current_time - self.real_time_state['last_movement']
        movement_stagnation = time_since_movement > self.config['ai_parameters']['movement_stagnation_timeout']
        return {
            'movement_stagnation': movement_stagnation,
            'time_since_movement': time_since_movement,
            'current_movement': movement_detected
        }

    def detect_frame_movement(self, frame) -> bool:
        """Detect movement between frames"""
        if self.previous_frame is None:
            self.previous_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            return False
        current_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frame_diff = cv2.absdiff(self.previous_frame, current_gray)
        movement_score = np.mean(frame_diff)
        self.previous_frame = current_gray
        return movement_score > 10.0

    def start_enhanced_monitoring(self):
        """Start all enhanced monitoring systems"""
        if not self.camera_enabled:
            print("❌ Camera not available. Starting limited monitoring...")
            return

        # Start video analysis in main thread for better real-time performance
        print("🚀 Enhanced AI monitoring system activated")
        self.log_event("enhanced_monitoring_start", "Enhanced AI monitoring started")
        self.enhanced_video_analysis_pipeline()

    def enhanced_video_analysis_pipeline(self):
        """Enhanced video analysis with improved fall detection"""
        print("🎥 Starting ENHANCED video analysis pipeline...")

        while self.is_running and self.camera_enabled:
            try:
                ret, frame = self.camera.read()
                if not ret:
                    print("❌ Failed to grab frame")
                    time.sleep(1)
                    continue

                self.frame_count += 1

                # Enhanced frame processing
                processed_frame = self.enhance_frame_quality(frame)

                # Parallel detection systems
                pose_data = self.detect_pose_landmarks(processed_frame)
                face_data = self.detect_facial_expressions(processed_frame)
                hand_data = self.detect_hand_gestures(processed_frame)
                movement_data = self.analyze_movement_patterns(processed_frame)

                # Enhanced risk assessment
                risk_analysis = self.assess_comprehensive_risk(
                    pose_data, face_data, hand_data, movement_data
                )

                # Update real-time state
                self.update_real_time_state(risk_analysis)

                # Generate enhanced visualization
                display_frame = self.create_enhanced_visualization(
                    processed_frame, pose_data, face_data, hand_data, risk_analysis
                )

                # Display enhanced monitoring dashboard
                cv2.imshow('Enhanced AI Elder Care Monitor - Fall Detection', display_frame)

                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

                time.sleep(0.03)  # ~30 FPS for smooth real-time analysis

            except Exception as e:
                self.log_event("enhanced_video_analysis_error", f"Enhanced video pipeline error: {e}")
                time.sleep(1)

    def log_event(self, event_type: str, description: str):
        """Enhanced event logging"""
        self.logger.info(f"{event_type}: {description}")

    def shutdown(self):
        """Enhanced shutdown system"""
        print("🛑 Shutting down Enhanced Elder Care System...")
        self.is_running = False
        if hasattr(self, 'camera') and self.camera.isOpened():
            self.camera.release()
        cv2.destroyAllWindows()
        self.log_event("enhanced_system_shutdown", "Enhanced Elder Care System stopped")


if __name__ == "__main__":
    enhanced_care = ImprovedElderCareSystem()

    try:
        enhanced_care.start_enhanced_monitoring()

    except KeyboardInterrupt:
        print("\n🛑 Enhanced system interrupted by user")
    except Exception as e:
        print(f"❌ Enhanced system error: {e}")
    finally:
        enhanced_care.shutdown()