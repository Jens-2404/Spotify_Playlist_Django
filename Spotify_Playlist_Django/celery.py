import os
from celery import Celery
from django.conf import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Spotify_Playlist_Django.settings')

app = Celery('Spotify_Playlist_Django')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat Schedule for periodic tasks
app.conf.beat_schedule = {
    'cleanup-old-generations': {
        'task': 'playlists.tasks.cleanup_old_generations',
        'schedule': 24 * 60 * 60.0,  # Every 24 hours
    },
    'sync-spotify-playlist-data': {
        'task': 'playlists.tasks.sync_spotify_playlist_data',
        'schedule': 60 * 60.0,  # Every hour
    },
}

app.conf.timezone = 'UTC'


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')