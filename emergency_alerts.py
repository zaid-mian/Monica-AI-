# emergency_alerts.py - Email + Twilio Calling
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

try:
    from twilio.rest import Client

    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False


class EmergencyAlerts:
    def __init__(self):
        # Email Configuration
        self.email_config = {
            'emergency_contacts': ['emergency@example.com'],
            'smtp_settings': {
                'server': 'smtp.gmail.com',
                'port': 587,
                'username': 'your_email@gmail.com',
                'password': 'your_app_password',
            }
        }

        # Twilio Configuration
        self.twilio_config = {
            'account_sid': 'your_twilio_sid',
            'auth_token': 'your_twilio_token',
            'from_number': '+your_twilio_phone'
        }

        # Emergency Contacts for Calls
        self.call_contacts = {
            'brother': '+1234567890',
            'sister': '+1234567891',
            'doctor': '+1234567892'
        }

    def send_emergency_email(self, emergency_type: str, message: str):
        """Send emergency email"""
        try:
            smtp = self.email_config['smtp_settings']
            contacts = self.email_config['emergency_contacts']

            email_msg = MIMEMultipart("alternative")
            email_msg["Subject"] = f"🚨 ELDER CARE ALERT: {emergency_type}"
            email_msg["From"] = smtp['username']

            html = f"""
            <html>
            <body>
                <h2 style="color: red;">🚨 ELDER CARE EMERGENCY</h2>
                <p><strong>Type:</strong> {emergency_type}</p>
                <p><strong>Message:</strong> {message}</p>
                <p><strong>Action:</strong> Please check immediately!</p>
            </body>
            </html>
            """

            email_msg.attach(MIMEText(html, "html"))

            with smtplib.SMTP(smtp['server'], smtp['port']) as server:
                server.starttls()
                server.login(smtp['username'], smtp['password'])

                for contact in contacts:
                    email_msg["To"] = contact
                    server.sendmail(smtp['username'], contact, email_msg.as_string())

            print("✅ Emergency email sent!")
            return True

        except Exception as e:
            print(f"❌ Email failed: {e}")
            return False

    def make_emergency_call(self, contact_name: str, emergency_type: str, message: str):
        """Make emergency call to specific contact"""
        if not TWILIO_AVAILABLE:
            return False

        if contact_name not in self.call_contacts:
            return False

        try:
            client = Client(self.twilio_config['account_sid'], self.twilio_config['auth_token'])

            call_msg = f"Emergency: {emergency_type}. {message}. Please check immediately."

            call = client.calls.create(
                twiml=f'<Response><Say>{call_msg}</Say></Response>',
                from_=self.twilio_config['from_number'],
                to=self.call_contacts[contact_name]
            )

            print(f"📞 Calling {contact_name}...")
            return True

        except Exception as e:
            print(f"❌ Call failed: {e}")
            return False

    def call_all_contacts(self, emergency_type: str, message: str):
        """Call all emergency contacts"""
        for name in self.call_contacts:
            self.make_emergency_call(name, emergency_type, message)

    def trigger_full_alert(self, emergency_type: str, message: str):
        """Send email + call all contacts"""
        self.send_emergency_email(emergency_type, message)
        self.call_all_contacts(emergency_type, message)