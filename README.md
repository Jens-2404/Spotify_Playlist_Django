# 🎵 Automatisierte Musik-Playlist-Generator

Ein Django-basierter Web-Service zur automatischen Erstellung und Verwaltung von Musik-Playlisten mit Spotify-Integration und YouTube-Video-Generierung.

## 🌟 Features

### 🎧 Playlist-Management
- ✅ **Automatische Playlist-Generierung** basierend auf Jahr, Genre und Popularität
- ✅ **Spotify Web API Integration** für Track-Suche und Metadaten
- ✅ **Intelligente Track-Auswahl** mit Duplikate-Erkennung
- ✅ **Direkte Spotify-Veröffentlichung** von generierten Playlisten
- ✅ **Echtzeit-Fortschrittsverfolgung** während der Generierung

### 👤 Benutzer-Management
- ✅ **Rollenverwaltung** (Administrator, Creator, Viewer)
- ✅ **Spotify OAuth Integration** für sichere API-Zugriffe
- ✅ **Activity Logging** für alle Benutzeraktionen
- ✅ **Personalisierte Dashboards** mit Statistiken

### 🎬 Video-Integration (Framework)
- ✅ **YouTube-Video-Generierung** für Playlist-Präsentationen
- ✅ **Template-basierte Video-Erstellung** (erweiterbar)
- ✅ **Automatische Thumbnail-Generierung**
- ✅ **Upload-Management** mit Fortschrittsanzeige

### 🔧 Technische Features
- ✅ **Background Tasks** mit Celery für asynchrone Verarbeitung
- ✅ **Responsive Web-Interface** mit Bootstrap 5
- ✅ **RESTful API-Endpoints** für Frontend-Integration
- ✅ **Umfassendes Admin-Panel** für Datenverwaltung
- ✅ **Logging & Monitoring** System

## 🚀 Quick Start

### Voraussetzungen

- Python 3.11+
- Redis Server (für Background Tasks)
- Spotify Developer Account
- Git

### Installation

1. **Repository klonen**
```bash
git clone https://github.com/Jens-2404/Spotify_Playlist_Django.git
cd Spotify_Playlist_Django
```

2. **Virtual Environment erstellen**
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```

3. **Dependencies installieren**
```bash
pip install -r requirements.txt
```

4. **Datenbank migrieren**
```bash
python manage.py migrate
```

5. **Admin-User erstellen**
```bash
python create_superuser.py
```

6. **Server starten**
```bash
python manage.py runserver
```

🌐 **Anwendung läuft auf:** http://localhost:8000

## ⚙️ Konfiguration

### Spotify API Setup

1. **Spotify App erstellen:** https://developer.spotify.com/dashboard
2. **Credentials in `settings.py` eintragen:**
```python
SPOTIFY_CLIENT_ID = 'your_client_id'
SPOTIFY_CLIENT_SECRET = 'your_client_secret'
SPOTIFY_REDIRECT_URI = 'http://localhost:8000/auth/spotify/callback/'
```

### Background Tasks (Optional)

Für automatische Playlist-Generierung Redis starten:

```bash
# Redis installieren und starten
redis-server

# Celery Worker starten (neues Terminal)
celery -A Spotify_Playlist_Django worker -l info
```

## 📱 Nutzung

### 1. **Anmelden**
- Standardbenutzer: `admin` / `admin123`
- Dashboard aufrufen: http://localhost:8000/dashboard/

### 2. **Genres erstellen**
- Admin-Panel: http://localhost:8000/admin/
- Genre hinzufügen (z.B. "Rock", "Pop", "Electronic")

### 3. **Playlist erstellen**
- "Neue Playlist" → Name, Jahr, Genre eingeben
- "Generieren" klicken → Automatische Track-Suche
- Fortschritt in Echtzeit verfolgen

### 4. **Spotify verbinden**
- Profil → "Mit Spotify verbinden"
- OAuth-Authentifizierung durchführen
- Playlisten direkt zu Spotify veröffentlichen

## 🏗️ Architektur

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Frontend  │    │  Django Backend │    │   Spotify API   │
│   (Bootstrap)   │◄──►│   (3 Django     │◄──►│   (Track Data)  │
│                 │    │    Apps)        │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │  Background     │    │   Database      │
                       │  Tasks (Celery) │◄──►│   (SQLite)      │
                       └─────────────────┘    └─────────────────┘
```

### Django Apps

- **`core`** - User-Management, Dashboard, Authentication
- **`playlists`** - Playlist-CRUD, Spotify-Integration, Track-Management
- **`videos`** - Video-Generierung, YouTube-Upload, Template-System

## 🧪 Testing

### Spotify Integration testen
```bash
python manage.py test_spotify --search "80s hits" --year 1985
```

### Unit Tests ausführen
```bash
python manage.py test
```

## 📊 API Endpoints

### Playlists
- `GET /playlists/` - Alle Playlists
- `POST /playlists/create/` - Neue Playlist
- `GET /playlists/{id}/` - Playlist-Details
- `POST /playlists/{id}/generate/` - Playlist generieren
- `POST /playlists/{id}/publish/` - Zu Spotify veröffentlichen

### API Data
- `GET /playlists/api/{id}/tracks/` - Playlist-Tracks (JSON)
- `GET /playlists/api/search/` - Track-Suche (JSON)
- `GET /core/api/stats/` - Dashboard-Statistiken (JSON)

## 🛠️ Development

### Entwicklungsumgebung

```bash
# Debug-Server mit Live-Reload
python manage.py runserver

# Django Shell
python manage.py shell

# Neue Migration erstellen
python manage.py makemigrations

# Database Shell
python manage.py dbshell
```

### Code-Struktur

```
Spotify_Playlist_Django/
├── core/                    # User & Dashboard Management
│   ├── models.py           # UserProfile, ActivityLog, SystemSettings
│   ├── views.py            # Dashboard, Profile, Spotify Auth
│   └── urls.py
├── playlists/              # Hauptfunktionalität
│   ├── models.py           # Playlist, Track, Genre, Generation
│   ├── views.py            # CRUD, Generation, Publishing
│   ├── services.py         # Spotify API Service, Generator
│   ├── tasks.py            # Background Tasks (Celery)
│   └── management/commands/ # CLI Commands
├── videos/                 # Video-Generation Framework
│   ├── models.py           # Video, VideoGeneration, Templates
│   └── views.py            # Video Management, YouTube Upload
└── templates/              # HTML Templates (Bootstrap 5)
    ├── base.html
    ├── core/               # Dashboard, Profile, Home
    ├── playlists/          # Playlist CRUD, Details
    └── videos/             # Video Management
```

## 🔒 Sicherheit

- ✅ **API-Keys ausgeschlossen** (.gitignore)
- ✅ **CSRF-Schutz** aktiviert
- ✅ **User-Authentication** erforderlich
- ✅ **Rollenverwaltung** für Zugriffskontrolle
- ✅ **Input-Validierung** in allen Formularen

## 🚧 Roadmap

### Geplante Features
- [ ] **Machine Learning** für bessere Track-Auswahl
- [ ] **Multi-Platform Support** (Apple Music, YouTube Music)
- [ ] **Collaborative Playlists** für Teams
- [ ] **Advanced Analytics** mit Charts und Trends
- [ ] **Mobile App** (React Native)
- [ ] **Playlist-Sharing** mit Social Features

### Bekannte Limitierungen
- Spotify API Rate Limits (100 Requests/Minute)
- Video-Generation benötigt zusätzliche Tools
- Redis für Production-Deployment erforderlich

## 📝 Lizenz

MIT License - siehe [LICENSE](LICENSE) für Details.

## 🤝 Contributing

1. Fork das Repository
2. Feature Branch erstellen (`git checkout -b feature/AmazingFeature`)
3. Änderungen committen (`git commit -m 'Add AmazingFeature'`)
4. Branch pushen (`git push origin feature/AmazingFeature`)
5. Pull Request erstellen

## 📞 Support

- **Issues:** https://github.com/Jens-2404/Spotify_Playlist_Django/issues
- **Dokumentation:** Siehe [PRD_for_Spotify_v2.md](PRD_for_Spotify_v2.md)
- **Wiki:** https://github.com/Jens-2404/Spotify_Playlist_Django/wiki

## 🙏 Credits

- **Django Framework** - Web Backend
- **Spotify Web API** - Musikdaten und Playlist-Management
- **Bootstrap 5** - Responsive UI Framework
- **Celery** - Background Task Processing
- **Spotipy** - Python Spotify API Wrapper

---

**🎵 Erstellt für Musikliebhaber und Playlist-Enthusiasten**

*Automatisiere deine Musikerfahrung und entdecke neue Songs basierend auf deinen Lieblingsjahren und -genres!*

---

🤖 *Generated with [Claude Code](https://claude.ai/code)*