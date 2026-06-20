from pathlib import Path

from playlist_downloader import PlaylistDowloader
from video_timestamps_recorder import VideoTimestampsRecorder


#region Steps
def download_videos(videos_folder:Path):
    playlist_url = "https://www.youtube.com/watch?v=SKLvpojAOP8&list=PLTXlRHNkU80obRITOAkKm7CLhiwML-S2g"
    PlaylistDowloader(playlist_url, videos_folder).download()
    
    
def make_timestamps(videos_folder:Path):
    timestamps_folder = Path("configs", "timestamps")
    ts_maker = VideoTimestampsRecorder(videos_folder, timestamps_folder)
    ts_maker.record_ts_for_all_videos()

#endregion

def do_all_steps():
    videos_folder = Path("assets", "videos")
    
    download_videos(videos_folder)
    make_timestamps(videos_folder)


if __name__ == "__main__":
    do_all_steps()
    