from pathlib import Path

from playlist_downloader import PlaylistDowloader


#region Steps
def download_videos(videos_folder:Path):
    playlist_url = "https://www.youtube.com/watch?v=SKLvpojAOP8&list=PLTXlRHNkU80obRITOAkKm7CLhiwML-S2g"
    PlaylistDowloader(playlist_url, videos_folder).download()
    
    

#endregion

def do_all_steps():
    videos_folder = Path("..", "assets", "videos")
    
    download_videos(videos_folder)


if __name__ == "__main__":
    do_all_steps()
    