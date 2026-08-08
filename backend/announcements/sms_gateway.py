"""
SMS Gateway abstraction — interface + mock implementation.
In production, swap MockSmsGateway for Semaphore/Twilio provider without touching business logic.
"""
from abc import ABC, abstractmethod
import random
import logging

class SmsGateway(ABC):
    @abstractmethod
    def send(self, to: str, message: str) -> dict:
        """Send SMS to a single recipient. Return dict {success: bool, response: str}"""
        pass

class MockSmsGateway(SmsGateway):
    """
    Sandbox / test gateway: simulates 95% delivery success, logs instead of calling real API.
    """
    def send(self, to: str, message: str) -> dict:
        if not to or to.strip() == "":
            return {"success": False, "response": "No contact number - flagged for siren fallback", "siren_fallback": True}
        # simulate Philippines number validation: should start with 09 or +63
        # For demo, 95% success
        success = random.random() < 0.95
        if success:
            return {"success": True, "response": f"Mock Delivered to {to}", "siren_fallback": False}
        else:
            return {"success": False, "response": f"Mock Failed: network error to {to}", "siren_fallback": False}

class SemaphoreGateway(SmsGateway):
    """Example real provider stub - implement with requests to Semaphore API"""
    def __init__(self, api_key, sender_name="SAFE-ALERT"):
        self.api_key = api_key
        self.sender_name = sender_name
    def send(self, to: str, message: str) -> dict:
        # Placeholder: in real deployment, do requests.post('https://api.semaphore.co/api/v4/messages', ...)
        # For now, delegate to mock
        logging.warning("SemaphoreGateway not configured, falling back to mock")
        return MockSmsGateway().send(to, message)

def get_gateway():
    from django.conf import settings
    provider = getattr(settings, 'SMS_GATEWAY_PROVIDER', 'mock')
    if provider == 'semaphore':
        return SemaphoreGateway(api_key=getattr(settings, 'SMS_GATEWAY_API_KEY', ''))
    # add twilio etc as needed
    return MockSmsGateway()
