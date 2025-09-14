import spotipy
from spotipy.oauth2 import SpotifyOAuth
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import logging
import time

from .models import Track, Genre, Playlist, PlaylistTrack
from core.models import ActivityLog

logger = logging.getLogger(__name__)


class SpotifyService:
    def __init__(self, user=None):
        self.user = user
        self.client_credentials_manager = None
        self.sp = None
        self.user_sp = None
        
        # Initialize public client for searching
        self._init_client_credentials()
        
        # Initialize user client if user is provided
        if user and hasattr(user, 'profile'):
            self._init_user_client()
    
    def _init_client_credentials(self):
        """Initialize Spotify client with client credentials flow for public data"""
        try:
            from spotipy.oauth2 import SpotifyClientCredentials
            client_credentials_manager = SpotifyClientCredentials(
                client_id=settings.SPOTIFY_CLIENT_ID,
                client_secret=settings.SPOTIFY_CLIENT_SECRET
            )
            self.sp = spotipy.Spotify(client_credentials_manager=client_credentials_manager)
        except Exception as e:
            logger.error(f"Failed to initialize Spotify client credentials: {e}")
    
    def _init_user_client(self):
        """Initialize Spotify client with user authentication"""
        if not self.user or not hasattr(self.user, 'profile'):
            return
        
        profile = self.user.profile
        if not profile.spotify_access_token:
            return
        
        # Check if token needs refresh
        if profile.spotify_token_expires_at and profile.spotify_token_expires_at <= timezone.now():
            if not self._refresh_user_token():
                return
        
        try:
            self.user_sp = spotipy.Spotify(auth=profile.spotify_access_token)
        except Exception as e:
            logger.error(f"Failed to initialize Spotify user client: {e}")
    
    def _refresh_user_token(self):
        """Refresh user's Spotify access token"""
        if not self.user or not hasattr(self.user, 'profile'):
            return False
        
        profile = self.user.profile
        if not profile.spotify_refresh_token:
            return False
        
        try:
            oauth = SpotifyOAuth(
                client_id=settings.SPOTIFY_CLIENT_ID,
                client_secret=settings.SPOTIFY_CLIENT_SECRET,
                redirect_uri=settings.SPOTIFY_REDIRECT_URI,
                scope=settings.SPOTIFY_SCOPE
            )
            
            token_info = oauth.refresh_access_token(profile.spotify_refresh_token)
            
            profile.spotify_access_token = token_info['access_token']
            if 'refresh_token' in token_info:
                profile.spotify_refresh_token = token_info['refresh_token']
            
            expires_in = token_info.get('expires_in', 3600)
            profile.spotify_token_expires_at = timezone.now() + timedelta(seconds=expires_in)
            profile.save()
            
            # Reinitialize user client
            self.user_sp = spotipy.Spotify(auth=profile.spotify_access_token)
            return True
            
        except Exception as e:
            logger.error(f"Failed to refresh Spotify token: {e}")
            return False
    
    def search_tracks(self, query, limit=50, year=None, genre=None):
        """Search for tracks on Spotify"""
        if not self.sp:
            raise Exception("Spotify client not initialized")
        
        # Build search query
        search_query = query
        if year:
            search_query += f" year:{year}"
        if genre:
            search_query += f" genre:{genre.lower()}"
        
        try:
            results = self.sp.search(q=search_query, type='track', limit=limit, market='DE')
            tracks = []
            
            for item in results['tracks']['items']:
                track_data = self._extract_track_data(item)
                tracks.append(track_data)
            
            return tracks
            
        except Exception as e:
            logger.error(f"Spotify search failed: {e}")
            raise Exception(f"Spotify search failed: {e}")
    
    def get_track(self, spotify_id):
        """Get a single track by Spotify ID"""
        if not self.sp:
            raise Exception("Spotify client not initialized")
        
        try:
            track = self.sp.track(spotify_id)
            return self._extract_track_data(track)
        except Exception as e:
            logger.error(f"Failed to get track {spotify_id}: {e}")
            return None
    
    def get_audio_features(self, spotify_ids):
        """Get audio features for multiple tracks"""
        if not self.sp:
            return {}
        
        try:
            # Spotify API supports max 100 IDs at once
            features_dict = {}
            for i in range(0, len(spotify_ids), 100):
                batch_ids = spotify_ids[i:i+100]
                features = self.sp.audio_features(batch_ids)
                
                for j, feature in enumerate(features):
                    if feature:
                        features_dict[batch_ids[j]] = feature
                        
                # Rate limiting
                time.sleep(0.1)
            
            return features_dict
            
        except Exception as e:
            logger.error(f"Failed to get audio features: {e}")
            return {}
    
    def _extract_track_data(self, item):
        """Extract track data from Spotify API response"""
        return {
            'spotify_id': item['id'],
            'title': item['name'],
            'artist': ', '.join([artist['name'] for artist in item['artists']]),
            'album': item['album']['name'],
            'year': self._extract_year(item['album']['release_date']),
            'duration_ms': item['duration_ms'],
            'popularity': item['popularity'],
            'preview_url': item['preview_url'],
            'external_urls': item['external_urls'],
        }
    
    def _extract_year(self, release_date):
        """Extract year from release date string"""
        try:
            if release_date:
                return int(release_date.split('-')[0])
        except:
            pass
        return None
    
    def create_or_update_track(self, track_data, genres=None):
        """Create or update a Track object from Spotify data"""
        track, created = Track.objects.get_or_create(
            spotify_id=track_data['spotify_id'],
            defaults=track_data
        )
        
        if not created:
            # Update existing track
            for key, value in track_data.items():
                setattr(track, key, value)
            track.save()
        
        # Add genres if provided
        if genres:
            track.genres.set(genres)
        
        return track, created
    
    def import_playlist_tracks(self, playlist, criteria=None):
        """Import tracks for a playlist based on criteria"""
        tracks = []
        
        try:
            # Build search queries based on criteria
            queries = self._build_search_queries(playlist, criteria)
            
            for query in queries:
                search_results = self.search_tracks(
                    query=query,
                    limit=20,
                    year=playlist.year,
                    genre=playlist.genre
                )
                
                for track_data in search_results:
                    track, created = self.create_or_update_track(
                        track_data, 
                        genres=[playlist.genre] if playlist.genre else []
                    )
                    tracks.append(track)
                    
                    if created and self.user:
                        ActivityLog.objects.create(
                            user=self.user,
                            action='playlist_generated',
                            description=f'Imported track: {track.title} by {track.artist}',
                            metadata={'track_id': track.id, 'playlist_id': playlist.id}
                        )
                
                # Rate limiting
                time.sleep(0.2)
            
            # Get audio features for imported tracks
            spotify_ids = [t.spotify_id for t in tracks if t.spotify_id]
            if spotify_ids:
                audio_features = self.get_audio_features(spotify_ids)
                for track in tracks:
                    if track.spotify_id in audio_features:
                        track.audio_features = audio_features[track.spotify_id]
                        track.save()
            
            return tracks
            
        except Exception as e:
            logger.error(f"Failed to import playlist tracks: {e}")
            raise Exception(f"Failed to import tracks: {e}")
    
    def _build_search_queries(self, playlist, criteria=None):
        """Build search queries based on playlist and criteria"""
        queries = []
        
        if playlist.year:
            # Year-based searches
            if playlist.genre:
                genre_name = playlist.genre.name.lower()
                queries.extend([
                    f"{genre_name} hits {playlist.year}",
                    f"top {genre_name} {playlist.year}",
                    f"best {genre_name} {playlist.year}",
                ])
            else:
                queries.extend([
                    f"hits {playlist.year}",
                    f"top songs {playlist.year}",
                    f"best of {playlist.year}",
                    f"chart {playlist.year}",
                ])
        elif playlist.genre:
            # Genre-based searches
            genre_name = playlist.genre.name.lower()
            queries.extend([
                f"top {genre_name}",
                f"best {genre_name}",
                f"{genre_name} classics",
                f"popular {genre_name}",
            ])
        else:
            # General searches
            queries.extend([
                "top hits",
                "popular songs",
                "chart hits",
            ])
        
        return queries[:5]  # Limit to 5 queries
    
    def create_spotify_playlist(self, playlist):
        """Create a playlist on Spotify"""
        if not self.user_sp:
            raise Exception("User not authenticated with Spotify")
        
        try:
            # Get user profile
            user_info = self.user_sp.current_user()
            spotify_user_id = user_info['id']
            
            # Create playlist
            spotify_playlist = self.user_sp.user_playlist_create(
                user=spotify_user_id,
                name=playlist.name,
                description=playlist.description or f"Generated playlist - {playlist.name}",
                public=playlist.is_public
            )
            
            # Update playlist with Spotify info
            playlist.spotify_id = spotify_playlist['id']
            playlist.spotify_url = spotify_playlist['external_urls']['spotify']
            playlist.save()
            
            # Add tracks to Spotify playlist
            if playlist.tracks.exists():
                track_uris = []
                for playlist_track in PlaylistTrack.objects.filter(playlist=playlist).order_by('position'):
                    if playlist_track.track.spotify_id:
                        track_uris.append(f"spotify:track:{playlist_track.track.spotify_id}")
                
                if track_uris:
                    # Spotify allows max 100 tracks at once
                    for i in range(0, len(track_uris), 100):
                        batch_uris = track_uris[i:i+100]
                        self.user_sp.playlist_add_items(playlist.spotify_id, batch_uris)
                        time.sleep(0.1)  # Rate limiting
            
            # Log activity
            if self.user:
                ActivityLog.objects.create(
                    user=self.user,
                    action='playlist_published',
                    description=f'Created Spotify playlist: {playlist.name}',
                    metadata={
                        'playlist_id': playlist.id,
                        'spotify_id': playlist.spotify_id,
                        'spotify_url': playlist.spotify_url
                    }
                )
            
            return spotify_playlist
            
        except Exception as e:
            logger.error(f"Failed to create Spotify playlist: {e}")
            raise Exception(f"Failed to create Spotify playlist: {e}")
    
    def update_spotify_playlist(self, playlist):
        """Update an existing Spotify playlist"""
        if not self.user_sp or not playlist.spotify_id:
            raise Exception("Playlist not linked to Spotify")
        
        try:
            # Update playlist details
            self.user_sp.playlist_change_details(
                playlist.spotify_id,
                name=playlist.name,
                description=playlist.description or f"Generated playlist - {playlist.name}",
                public=playlist.is_public
            )
            
            # Get current tracks in Spotify playlist
            current_tracks = self.user_sp.playlist_tracks(playlist.spotify_id)
            current_track_ids = [track['track']['id'] for track in current_tracks['items']]
            
            # Get desired tracks
            desired_tracks = []
            for playlist_track in PlaylistTrack.objects.filter(playlist=playlist).order_by('position'):
                if playlist_track.track.spotify_id:
                    desired_tracks.append(playlist_track.track.spotify_id)
            
            # Remove tracks that are no longer needed
            tracks_to_remove = [f"spotify:track:{tid}" for tid in current_track_ids if tid not in desired_tracks]
            if tracks_to_remove:
                for i in range(0, len(tracks_to_remove), 100):
                    batch_uris = tracks_to_remove[i:i+100]
                    self.user_sp.playlist_remove_all_occurrences_of_items(playlist.spotify_id, batch_uris)
                    time.sleep(0.1)
            
            # Add new tracks
            tracks_to_add = [f"spotify:track:{tid}" for tid in desired_tracks if tid not in current_track_ids]
            if tracks_to_add:
                for i in range(0, len(tracks_to_add), 100):
                    batch_uris = tracks_to_add[i:i+100]
                    self.user_sp.playlist_add_items(playlist.spotify_id, batch_uris)
                    time.sleep(0.1)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update Spotify playlist: {e}")
            raise Exception(f"Failed to update Spotify playlist: {e}")


class PlaylistGeneratorService:
    def __init__(self, user=None):
        self.user = user
        self.spotify_service = SpotifyService(user)
    
    def generate_playlist(self, playlist):
        """Generate tracks for a playlist automatically"""
        try:
            # Import tracks from Spotify
            imported_tracks = self.spotify_service.import_playlist_tracks(playlist)
            
            if not imported_tracks:
                raise Exception("No tracks could be imported")
            
            # Filter and select best tracks
            selected_tracks = self._select_best_tracks(imported_tracks, playlist)
            
            # Add tracks to playlist
            self._add_tracks_to_playlist(playlist, selected_tracks)
            
            return selected_tracks
            
        except Exception as e:
            logger.error(f"Playlist generation failed: {e}")
            raise
    
    def _select_best_tracks(self, tracks, playlist, max_tracks=25):
        """Select the best tracks based on popularity and criteria"""
        # Remove duplicates
        unique_tracks = {}
        for track in tracks:
            key = f"{track.title.lower()}_{track.artist.lower()}"
            if key not in unique_tracks or track.popularity > unique_tracks[key].popularity:
                unique_tracks[key] = track
        
        tracks = list(unique_tracks.values())
        
        # Sort by popularity
        tracks.sort(key=lambda t: t.popularity or 0, reverse=True)
        
        # Select top tracks
        return tracks[:max_tracks]
    
    def _add_tracks_to_playlist(self, playlist, tracks):
        """Add tracks to playlist in order"""
        # Clear existing tracks
        PlaylistTrack.objects.filter(playlist=playlist).delete()
        
        # Add new tracks
        for i, track in enumerate(tracks, 1):
            PlaylistTrack.objects.create(
                playlist=playlist,
                track=track,
                position=i
            )