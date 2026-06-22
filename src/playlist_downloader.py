import yt_dlp
from pathlib import Path

class PlaylistDowloader:
    
    def __init__(self, playlist_url:str, output_folder:Path, playlist_items:str|None = None) -> None:
        self.playlist_url = playlist_url
        self.output_folder = output_folder
        self.playlist_items = playlist_items
    
    def download(self) -> None:
        #TODO: ask if you want to begin the download
        
        options = {
            # Video format
            "format": "bestvideo+bestaudio",    #Format de la vidéo et du son téléchargés séparéments
            "merge_output_format": "mp4",       #Format dans lequel on veut le fichier avec la vidéo et le son mergés

            # File path
            "outtmpl": str(self.output_folder / "%(playlist_index)03d_%(title)s.%(ext)s"),   #Template du nom des vidéos téléchargées
            "restrictfilenames": True,          #Restreint le nom des fichiers aux charactères classiques

            # Download limitations
            "sleep_interval": 2,                #attend 2s entre chaque vidéo
            "max_sleep_interval": 10,           #jusqu'à 5s aléatoirement
            "sleep_interval_requests": 1,       #attend aussi entre les requêtes
            "ratelimit": 2_000_000,             #limite la vitesse de téléchargement (en bytes/s)
            
            # Additionnal output
            "writeinfojson": True,              #Ecrire ou non les infos de la vidéo distante dans un json
        }
        if self.playlist_items is not None:
            options["playlist_items"] = self.playlist_items

        with yt_dlp.YoutubeDL(options) as ydl: #type: ignore
            ydl.download([self.playlist_url])
    
    