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
            "format": "bestvideo+bestaudio",    #Separate audio and video formats (they are downloaded separatly)
            "merge_output_format": "mp4",       #Format of the final video (with audio and video merged)

            # File path
            "outtmpl": str(self.output_folder / "%(playlist_index)03d_%(title)s.%(ext)s"),   #Final videos template
            "restrictfilenames": True,          #Restrict file names to "normal" caracters

            # Download limitations
            "sleep_interval": 2,                #Min wait between each video download
            "max_sleep_interval": 10,           #Max wait between each video download
            "sleep_interval_requests": 1,       #Also wait between requests
            "ratelimit": 2_000_000,             #Limit download speed (in bytes/s)
            
            # Additionnal output
            "writeinfojson": True,              #Write youtube video infos in json
        }
        if self.playlist_items is not None:
            options["playlist_items"] = self.playlist_items

        with yt_dlp.YoutubeDL(options) as ydl:                  #type: ignore
            ydl.download([self.playlist_url])
    
    