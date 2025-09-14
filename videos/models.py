from django.db import models
from django.contrib.auth.models import User
from playlists.models import Playlist


class Video(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('generating', 'Generating'),
        ('ready', 'Ready'),
        ('uploaded', 'Uploaded'),
        ('error', 'Error'),
    ]
    
    playlist = models.OneToOneField(Playlist, on_delete=models.CASCADE, related_name='video')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_videos')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    duration_seconds = models.IntegerField(null=True, blank=True)
    
    # File paths
    video_file_path = models.CharField(max_length=500, blank=True)
    thumbnail_path = models.CharField(max_length=500, blank=True)
    
    # YouTube integration
    youtube_id = models.CharField(max_length=100, blank=True, null=True)
    youtube_url = models.URLField(blank=True, null=True)
    
    # Video generation settings
    template = models.CharField(max_length=100, default='standard')
    settings = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    uploaded_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Video for {self.playlist.name}"


class VideoGeneration(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('preparing', 'Preparing'),
        ('rendering', 'Rendering'),
        ('uploading', 'Uploading'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    video = models.OneToOneField(Video, on_delete=models.CASCADE, related_name='generation')
    started_by = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    progress = models.IntegerField(default=0)
    current_step = models.CharField(max_length=100, blank=True)
    log_messages = models.JSONField(default=list, blank=True)
    error_message = models.TextField(blank=True)
    
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Video generation for {self.video.playlist.name} - {self.status}"


class VideoTemplate(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    template_file = models.CharField(max_length=500)
    settings_schema = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name
