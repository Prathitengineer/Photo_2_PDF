from django.db import models
from django.contrib.auth.models import User
import os
import uuid
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
import shutil

def user_upload_path(instance, filename):
    if instance.user:
        user_folder = f"user_{instance.user.id}"
    else:
        user_folder = f"guest_{instance.guest_account.guest_id}"
    
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    return os.path.join('uploads', user_folder, filename)

class GuestAccount(models.Model):
    guest_id = models.CharField(max_length=10, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    def is_expired(self):
        expiry_time = self.last_activity + timedelta(minutes=settings.GUEST_ACCOUNT_EXPIRY_MINUTES)
        return timezone.now() > expiry_time
    
    def delete_with_files(self):
        """Delete guest account and all associated files"""
        # Delete all photos associated with this guest account
        photos = Photo.objects.filter(guest_account=self)
        for photo in photos:
            photo.delete()  # This will delete the image file too
        
        # Delete the guest folder
        guest_folder = os.path.join(settings.MEDIA_ROOT, 'uploads', f'guest_{self.guest_id}')
        if os.path.exists(guest_folder):
            shutil.rmtree(guest_folder)
        
        # Delete the guest account
        self.delete()
    
    def __str__(self):
        return f"Guest_{self.guest_id}"

class Photo(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    guest_account = models.ForeignKey(GuestAccount, on_delete=models.CASCADE, null=True, blank=True)
    image = models.ImageField(upload_to=user_upload_path)
    original_name = models.CharField(max_length=255)
    upload_date = models.DateTimeField(auto_now_add=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.original_name
    
    def delete(self, *args, **kwargs):
        # Delete the actual image file when model is deleted
        if self.image:
            if os.path.isfile(self.image.path):
                os.remove(self.image.path)
        super().delete(*args, **kwargs)
    
    @classmethod
    def cleanup_user_photos(cls, user):
        """Delete all photos and folders for a specific user"""
        photos = cls.objects.filter(user=user)
        for photo in photos:
            photo.delete()
        
        # Delete user folder
        user_folder = os.path.join(settings.MEDIA_ROOT, 'uploads', f'user_{user.id}')
        if os.path.exists(user_folder):
            shutil.rmtree(user_folder)
    
    @classmethod
    def cleanup_guest_photos(cls, guest_account):
        """Delete all photos and folders for a specific guest account"""
        photos = cls.objects.filter(guest_account=guest_account)
        for photo in photos:
            photo.delete()
        
        # Delete guest folder
        guest_folder = os.path.join(settings.MEDIA_ROOT, 'uploads', f'guest_{guest_account.guest_id}')
        if os.path.exists(guest_folder):
            shutil.rmtree(guest_folder)