from pathlib import Path

from playlist_downloader import PlaylistDowloader
from video_timestamps_recorder import VideoTimestampsRecorder
from parts_org_type_recorder import OrgTypeRecorder
from anki_data_creator import AnkiDataCreator


#region Steps
def download_videos(videos_folder:Path):
    playlist_url = "https://www.youtube.com/watch?v=SKLvpojAOP8&list=PLTXlRHNkU80obRITOAkKm7CLhiwML-S2g"
    PlaylistDowloader(playlist_url, videos_folder).download()
    
    
def record_timestamps(videos_folder:Path, timestamps_folder:Path):
    ts_maker = VideoTimestampsRecorder(videos_folder, timestamps_folder)
    ts_maker.record_ts_for_all_videos()


def record_org_types(videos_folder:Path, timestamps_folder:Path, ss_folder:Path, org_types_path:Path):
    recorder = OrgTypeRecorder(videos_folder, timestamps_folder, ss_folder, org_types_path)
    recorder.record_org_type_for_all_videos()
    
    
def create_anki_data(
    videos_folder:Path,
    timestamps_folder:Path,
    ss_folder:Path,
    org_types_path:Path,
    parts_boxes_path:Path,
    anki_media_folder:Path,
    deck_data_path:Path,
    debug: bool = False,
):
    creator = AnkiDataCreator(
        videos_folder,
        timestamps_folder,
        ss_folder,
        org_types_path,
        parts_boxes_path,
        anki_media_folder,
        deck_data_path,
        debug=debug
    )
    creator.create_anki_data()
#endregion

def do_all_steps(debug: bool = False):
    configs_folder = Path("configs")
    
    videos_folder = Path("assets", "videos")
    timestamps_folder = configs_folder / "timestamps"
    org_types_path = configs_folder / "org_types.csv"
    
    ss_folder = Path("assets", "images", "video_screenshots")
    
    parts_boxes_path = configs_folder / "parts_boxes.json"
    
    anki_media_folder = Path.home() / "AppData" / "Roaming" / "Anki2" / "User 1" / "collection.media"
    
    deck_data_path = Path("output", "deck_import_data.csv")

    
    download_videos(videos_folder)
    record_timestamps(videos_folder, timestamps_folder)
    record_org_types(videos_folder, timestamps_folder, ss_folder, org_types_path)
    create_anki_data(
        videos_folder,
        timestamps_folder,
        ss_folder,
        org_types_path,
        parts_boxes_path,
        anki_media_folder,
        deck_data_path,
        debug=debug,
    )


if __name__ == "__main__":
    do_all_steps(debug = True)
    