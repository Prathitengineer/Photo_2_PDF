from django.utils import timezone
from datetime import timedelta
from .models import GuestAccount, Photo
from django.conf import settings
import os
import shutil

class GuestAccountCleanupMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Cleanup expired guest accounts periodically
        self.cleanup_expired_guest_accounts()
        
        # Cleanup when session expires (browser closes)
        if hasattr(request, 'session') and not request.session.session_key:
            self.cleanup_session_data(request)
        
        return response

    def cleanup_expired_guest_accounts(self):
        """Clean up expired guest accounts and their files"""
        expired_accounts = GuestAccount.objects.filter(is_active=True)
        expired_accounts = [account for account in expired_accounts if account.is_expired()]
        
        for account in expired_accounts:
            try:
                Photo.cleanup_guest_photos(account)
                account.is_active = False
                account.save()
                print(f"Cleaned up expired guest account: {account.guest_id}")
            except Exception as e:
                print(f"Error cleaning up guest account {account.guest_id}: {e}")

    def cleanup_session_data(self, request):
        """Clean up data when session expires"""
        # If user was logged in as guest, cleanup their data
        guest_id = request.session.get('guest_id')
        if guest_id:
            try:
                guest_account = GuestAccount.objects.get(guest_id=guest_id, is_active=True)
                Photo.cleanup_guest_photos(guest_account)
                guest_account.is_active = False
                guest_account.save()
                print(f"Cleaned up guest session data: {guest_id}")
            except GuestAccount.DoesNotExist:
                pass