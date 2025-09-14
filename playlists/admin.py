from django.contrib import admin
from .models import Genre, Track, Playlist, PlaylistTrack, PlaylistGeneration


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']
    readonly_fields = ['created_at']


@admin.register(Track)
class TrackAdmin(admin.ModelAdmin):
    list_display = ['title', 'artist', 'album', 'year', 'popularity']
    list_filter = ['year', 'genres', 'created_at']
    search_fields = ['title', 'artist', 'album', 'spotify_id']
    filter_horizontal = ['genres']
    readonly_fields = ['spotify_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'artist', 'album', 'year')
        }),
        ('Spotify Data', {
            'fields': ('spotify_id', 'popularity', 'duration_ms', 'preview_url', 'external_urls'),
            'classes': ('collapse',)
        }),
        ('Classification', {
            'fields': ('genres',)
        }),
        ('Technical Data', {
            'fields': ('audio_features',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class PlaylistTrackInline(admin.TabularInline):
    model = PlaylistTrack
    extra = 0
    readonly_fields = ['added_at']


@admin.register(Playlist)
class PlaylistAdmin(admin.ModelAdmin):
    list_display = ['name', 'creator', 'status', 'year', 'genre', 'is_public', 'created_at']
    list_filter = ['status', 'is_public', 'genre', 'year', 'created_at']
    search_fields = ['name', 'description', 'creator__username']
    readonly_fields = ['spotify_id', 'spotify_url', 'created_at', 'updated_at', 'published_at']
    inlines = [PlaylistTrackInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'creator', 'is_public')
        }),
        ('Generation Criteria', {
            'fields': ('year', 'genre', 'criteria')
        }),
        ('Status & Publication', {
            'fields': ('status', 'spotify_id', 'spotify_url', 'published_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(PlaylistGeneration)
class PlaylistGenerationAdmin(admin.ModelAdmin):
    list_display = ['playlist', 'started_by', 'status', 'progress', 'started_at']
    list_filter = ['status', 'started_at']
    search_fields = ['playlist__name', 'started_by__username']
    readonly_fields = ['started_at', 'completed_at']
    
    fieldsets = (
        ('Generation Info', {
            'fields': ('playlist', 'started_by', 'status', 'progress')
        }),
        ('Messages & Errors', {
            'fields': ('log_messages', 'error_message'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('started_at', 'completed_at')
        }),
    )
