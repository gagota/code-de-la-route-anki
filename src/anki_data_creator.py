from pathlib import Path
import pandas as pd
from pydantic import BaseModel




class _VideoData(BaseModel):
    video_path: Path
    ts_df: pd.DataFrame|None = None
    org_types_df: pd.DataFrame|None = None
    ss_folder: Path|None = None




class AnkiDataCreator:
    parts_boxes_path:Path
    
    videos_data: dict[str, _VideoData]


    def __init__(
        self,
        videos_folder: Path,
        timestamps_folder:Path,
        ss_folder:Path,
        org_types_path:Path,
        parts_boxes_path:Path,
    ):
        self.parts_boxes_path = parts_boxes_path
        
        video_paths = [video_path for video_path in videos_folder.iterdir() if video_path.suffix == ".mp4"]
        self.videos_data = {video_path.stem: _VideoData(video_path=video_path) for video_path in video_paths}
        
        
        ts_paths = {ts_path.stem: ts_path for ts_path in timestamps_folder.iterdir()}
        for video_name, video_data in self.videos_data.items():
            # Filter videos with no timestamps made
            if video_name not in ts_paths.keys():
                self.videos_data.pop(video_name)
            
            else:
                ts_path = ts_paths[video_name]
                video_data.ts_df = pd.read_csv(ts_path)
        
        
        org_types_df = pd.read_csv(org_types_path).set_index(["video_name", "video_section"])
        videos_with_org_types = set(org_types_df.index.get_level_values("video_name"))
        for video_name, video_data in self.videos_data.items():
            if video_name not in videos_with_org_types:
                self.videos_data.pop(video_name)
            
            else:
                video_data.org_types_df = org_types_df.loc[(video_name, slice(None)), :]
        
        ss_videos_folders = {path.name: path for path in ss_folder.iterdir() if path.is_dir()}
        for video_name, video_data in self.videos_data.items():
            if video_name not in ss_videos_folders.keys():
                self.videos_data.pop(video_name)
            
            else:
                video_data.ss_folder = ss_videos_folders[video_name]

        
                
        
    def _extract_audios(self):
        pass #TODO
    
    
    def _extract_pictures(self):
        pass #TODO
    
    
    def _extract_texts(self):
        pass #TODO
    
    
    def _guess_good_answers(self):
        pass #TODO
    
    
    def _make_cards_fields(self):
        pass #TODO
    
    
        
    def create_anki_data(self):
        self._extract_audios()
        self._extract_pictures()
        self._extract_texts()
        self._guess_good_answers()
        self._make_cards_fields()