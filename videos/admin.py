from django.contrib import admin
from .models import Video, VideoGeneration, VideoTemplate


@admin.register(VideoTemplate)
class VideoTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ['title', 'playlist', 'creator', 'status', 'duration_seconds', 'created_at']
    list_filter = ['status', 'template', 'created_at']
    search_fields = ['title', 'description', 'playlist__name', 'creator__username']
    readonly_fields = ['youtube_id', 'youtube_url', 'created_at', 'updated_at', 'uploaded_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('playlist', 'title', 'description', 'creator')
        }),
        ('Video Settings', {
            'fields': ('template', 'duration_seconds', 'settings')
        }),
        ('File Paths', {
            'fields': ('video_file_path', 'thumbnail_path'),
            'classes': ('collapse',)
        }),
        ('YouTube Integration', {
            'fields': ('youtube_id', 'youtube_url', 'uploaded_at'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(VideoGeneration)
class VideoGenerationAdmin(admin.ModelAdmin):
    list_display = ['video', 'started_by', 'status', 'progress', 'current_step', 'started_at']
    list_filter = ['status', 'started_at']
    search_fields = ['video__title', 'started_by__username', 'current_step']
    readonly_fields = ['started_at', 'completed_at']
    
    fieldsets = (
        ('Generation Info', {
            'fields': ('video', 'started_by', 'status', 'progress', 'current_step')
        }),
        ('Messages & Errors', {
            'fields': ('log_messages', 'error_message'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('started_at', 'completed_at')
        }),
    )
