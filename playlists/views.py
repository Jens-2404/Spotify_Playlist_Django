from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q
import json

from .models import Playlist, Track, Genre, PlaylistGeneration, PlaylistTrack
from core.models import ActivityLog


class PlaylistListView(LoginRequiredMixin, ListView):
    model = Playlist
    template_name = 'playlists/playlist_list.html'
    context_object_name = 'playlists'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Playlist.objects.filter(creator=self.request.user)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(description__icontains=search)
            )
        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')


class PlaylistDetailView(LoginRequiredMixin, DetailView):
    model = Playlist
    template_name = 'playlists/playlist_detail.html'
    context_object_name = 'playlist'
    
    def get_queryset(self):
        return Playlist.objects.filter(creator=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        playlist = self.object
        
        # Get playlist tracks in order
        context['playlist_tracks'] = PlaylistTrack.objects.filter(
            playlist=playlist
        ).select_related('track').order_by('position')
        
        # Check if generation is in progress
        try:
            context['generation'] = playlist.generation
        except PlaylistGeneration.DoesNotExist:
            context['generation'] = None
        
        return context


class PlaylistCreateView(LoginRequiredMixin, CreateView):
    model = Playlist
    template_name = 'playlists/playlist_form.html'
    fields = ['name', 'description', 'year', 'genre', 'is_public']
    
    def form_valid(self, form):
        form.instance.creator = self.request.user
        response = super().form_valid(form)
        
        # Log activity
        ActivityLog.objects.create(
            user=self.request.user,
            action='playlist_created',
            description=f'Created playlist: {self.object.name}',
            ip_address=self.request.META.get('REMOTE_ADDR')
        )
        
        messages.success(self.request, f'Playlist "{self.object.name}" created successfully!')
        return response
    
    def get_success_url(self):
        return reverse_lazy('playlists:playlist_detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['genres'] = Genre.objects.all().order_by('name')
        return context


class PlaylistUpdateView(LoginRequiredMixin, UpdateView):
    model = Playlist
    template_name = 'playlists/playlist_form.html'
    fields = ['name', 'description', 'year', 'genre', 'is_public']
    
    def get_queryset(self):
        return Playlist.objects.filter(creator=self.request.user)
    
    def get_success_url(self):
        return reverse_lazy('playlists:playlist_detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['genres'] = Genre.objects.all().order_by('name')
        return context


class PlaylistDeleteView(LoginRequiredMixin, DeleteView):
    model = Playlist
    template_name = 'playlists/playlist_confirm_delete.html'
    success_url = reverse_lazy('playlists:playlist_list')
    
    def get_queryset(self):
        return Playlist.objects.filter(creator=self.request.user)


class PlaylistGenerateView(LoginRequiredMixin, TemplateView):
    def post(self, request, pk):
        playlist = get_object_or_404(Playlist, pk=pk, creator=request.user)
        
        if playlist.status == 'generating':
            messages.warning(request, 'Playlist generation is already in progress.')
            return redirect('playlists:playlist_detail', pk=pk)
        
        # Create or update generation record
        generation, created = PlaylistGeneration.objects.get_or_create(
            playlist=playlist,
            defaults={
                'started_by': request.user,
                'status': 'pending'
            }
        )
        
        if not created:
            generation.status = 'pending'
            generation.progress = 0
            generation.error_message = ''
            generation.save()
        
        # Update playlist status
        playlist.status = 'generating'
        playlist.save()
        
        # Trigger background task for playlist generation
        from .tasks import generate_playlist_task
        generate_playlist_task.delay(playlist.id)
        
        # Log activity
        ActivityLog.objects.create(
            user=request.user,
            action='playlist_generated',
            description=f'Started generating playlist: {playlist.name}',
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, f'Playlist generation started for "{playlist.name}"!')
        return redirect('playlists:playlist_detail', pk=pk)


class PlaylistPublishView(LoginRequiredMixin, TemplateView):
    def post(self, request, pk):
        playlist = get_object_or_404(Playlist, pk=pk, creator=request.user)
        
        if playlist.status != 'ready':
            messages.error(request, 'Playlist must be ready before publishing.')
            return redirect('playlists:playlist_detail', pk=pk)
        
        # Trigger background task for Spotify publishing
        from .tasks import publish_playlist_to_spotify_task
        publish_playlist_to_spotify_task.delay(playlist.id)
        
        # Log activity
        ActivityLog.objects.create(
            user=request.user,
            action='playlist_published',
            description=f'Published playlist to Spotify: {playlist.name}',
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, f'Playlist "{playlist.name}" published to Spotify!')
        return redirect('playlists:playlist_detail', pk=pk)


class GenerationStatusView(LoginRequiredMixin, DetailView):
    model = PlaylistGeneration
    template_name = 'playlists/generation_status.html'
    context_object_name = 'generation'
    
    def get_queryset(self):
        return PlaylistGeneration.objects.filter(started_by=self.request.user)


class PlaylistTracksAPIView(LoginRequiredMixin, TemplateView):
    def get(self, request, pk):
        playlist = get_object_or_404(Playlist, pk=pk, creator=request.user)
        
        tracks = PlaylistTrack.objects.filter(
            playlist=playlist
        ).select_related('track').order_by('position')
        
        track_data = [
            {
                'id': pt.track.id,
                'title': pt.track.title,
                'artist': pt.track.artist,
                'album': pt.track.album,
                'year': pt.track.year,
                'duration_ms': pt.track.duration_ms,
                'position': pt.position,
                'spotify_id': pt.track.spotify_id,
                'preview_url': pt.track.preview_url,
            }
            for pt in tracks
        ]
        
        return JsonResponse({
            'tracks': track_data,
            'total_tracks': len(track_data),
            'total_duration': sum(t.track.duration_ms or 0 for t in tracks)
        })


class TrackSearchAPIView(LoginRequiredMixin, TemplateView):
    def get(self, request):
        query = request.GET.get('q', '').strip()
        
        if not query or len(query) < 2:
            return JsonResponse({'tracks': []})
        
        tracks = Track.objects.filter(
            Q(title__icontains=query) |
            Q(artist__icontains=query) |
            Q(album__icontains=query)
        ).order_by('title')[:20]
        
        track_data = [
            {
                'id': track.id,
                'title': track.title,
                'artist': track.artist,
                'album': track.album,
                'year': track.year,
                'duration_ms': track.duration_ms,
                'spotify_id': track.spotify_id,
                'preview_url': track.preview_url,
            }
            for track in tracks
        ]
        
        return JsonResponse({'tracks': track_data})
