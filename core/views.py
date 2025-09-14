from django.shortcuts import render, redirect
from django.views.generic import TemplateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.db.models import Count, Q
from django.utils import timezone
import requests
from urllib.parse import urlencode

from .models import UserProfile, ActivityLog
from playlists.models import Playlist, PlaylistGeneration
from videos.models import Video, VideoGeneration


class HomeView(TemplateView):
    template_name = 'core/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Public statistics
        context['total_playlists'] = Playlist.objects.filter(is_public=True).count()
        context['total_published'] = Playlist.objects.filter(status='published').count()
        context['recent_playlists'] = Playlist.objects.filter(
            is_public=True, status='published'
        ).order_by('-published_at')[:5]
        
        return context


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'core/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # User playlists
        user_playlists = Playlist.objects.filter(creator=user)
        context['my_playlists'] = user_playlists.order_by('-created_at')[:10]
        context['playlist_count'] = user_playlists.count()
        
        # Generation statistics
        context['generating_count'] = user_playlists.filter(
            status='generating'
        ).count()
        context['published_count'] = user_playlists.filter(
            status='published'
        ).count()
        
        # Recent activity
        context['recent_activities'] = ActivityLog.objects.filter(
            user=user
        ).order_by('-created_at')[:10]
        
        # Video statistics
        user_videos = Video.objects.filter(creator=user)
        context['video_count'] = user_videos.count()
        context['videos_ready'] = user_videos.filter(status='ready').count()
        
        return context


class ProfileView(LoginRequiredMixin, UpdateView):
    model = UserProfile
    template_name = 'core/profile.html'
    fields = ['preferences']
    success_url = reverse_lazy('core:profile')
    
    def get_object(self):
        profile, created = UserProfile.objects.get_or_create(user=self.request.user)
        return profile


class SpotifyAuthView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        from django.conf import settings
        
        params = {
            'client_id': settings.SPOTIFY_CLIENT_ID,
            'response_type': 'code',
            'redirect_uri': settings.SPOTIFY_REDIRECT_URI,
            'scope': settings.SPOTIFY_SCOPE,
            'state': request.user.id,
        }
        
        auth_url = 'https://accounts.spotify.com/authorize?' + urlencode(params)
        return redirect(auth_url)


class SpotifyCallbackView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        from django.conf import settings
        
        code = request.GET.get('code')
        state = request.GET.get('state')
        
        if not code or str(request.user.id) != state:
            return redirect('core:dashboard')
        
        # Exchange code for access token
        token_data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': settings.SPOTIFY_REDIRECT_URI,
            'client_id': settings.SPOTIFY_CLIENT_ID,
            'client_secret': settings.SPOTIFY_CLIENT_SECRET,
        }
        
        response = requests.post(
            'https://accounts.spotify.com/api/token',
            data=token_data
        )
        
        if response.status_code == 200:
            token_info = response.json()
            profile = request.user.profile
            profile.spotify_access_token = token_info.get('access_token')
            profile.spotify_refresh_token = token_info.get('refresh_token')
            
            expires_in = token_info.get('expires_in', 3600)
            profile.spotify_token_expires_at = timezone.now() + timezone.timedelta(seconds=expires_in)
            profile.save()
            
            # Log activity
            ActivityLog.objects.create(
                user=request.user,
                action='user_login',
                description='Connected to Spotify',
                ip_address=request.META.get('REMOTE_ADDR')
            )
        
        return redirect('core:dashboard')


class StatsAPIView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        user = request.user
        
        # Playlist stats by status
        playlist_stats = Playlist.objects.filter(creator=user).aggregate(
            total=Count('id'),
            draft=Count('id', filter=Q(status='draft')),
            generating=Count('id', filter=Q(status='generating')),
            ready=Count('id', filter=Q(status='ready')),
            published=Count('id', filter=Q(status='published')),
            error=Count('id', filter=Q(status='error')),
        )
        
        # Video stats
        video_stats = Video.objects.filter(creator=user).aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            generating=Count('id', filter=Q(status='generating')),
            ready=Count('id', filter=Q(status='ready')),
            uploaded=Count('id', filter=Q(status='uploaded')),
        )
        
        # Recent generation activity
        recent_generations = PlaylistGeneration.objects.filter(
            started_by=user
        ).order_by('-started_at')[:5]
        
        generation_data = [
            {
                'id': gen.id,
                'playlist_name': gen.playlist.name,
                'status': gen.status,
                'progress': gen.progress,
                'started_at': gen.started_at.isoformat(),
            }
            for gen in recent_generations
        ]
        
        return JsonResponse({
            'playlists': playlist_stats,
            'videos': video_stats,
            'recent_generations': generation_data,
        })
