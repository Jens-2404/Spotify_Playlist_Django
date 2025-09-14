#!/usr/bin/env python
import os
import sys
import django
from django.conf import settings
from django.contrib.auth import get_user_model

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Spotify_Playlist_Django.settings')
    django.setup()
    
    User = get_user_model()
    
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        print('Superuser created successfully!')
        print('Username: admin')
        print('Password: admin123')
    else:
        print('Superuser already exists!')