from pathlib import Path
import pandas as pd
from pydantic import BaseModel, Field, AliasChoices, ConfigDict
from typing import Self, Annotated
import subprocess
from PIL import Image
import json
import numpy as np
import shutil

print("importing easyocr...")
import easyocr
print("importing easyocr done.")



def extract_audio_at(start:float, end:float, video_path:str, output_audio_path:str):
    subprocess.run([
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "warning",
        "-i", video_path,
        "-ss", str(start),
        "-to", str(end),
        "-vn", #disable video (keep only audio)
        "-y", #overwrite existing output
        output_audio_path
    ])
    
    print(f"Saved audio in {output_audio_path}")



class _SectionTimestamps(BaseModel):
    question: float
    explaination_start: float
    answer: float
    explaination_end: float


class _PartBox(BaseModel):
    model_config = ConfigDict(frozen=True)

    top: float
    left: float
    bottom: float
    right: float


class _PartsBoxes(BaseModel):
    model_config = ConfigDict(frozen=True)

    picture: _PartBox
    question: _PartBox
    sub_question_1: _PartBox|None = None
    option_a: _PartBox
    option_b: _PartBox
    sub_question_2: _PartBox|None = None
    option_c: _PartBox
    option_d: _PartBox


class _Texts(BaseModel):
    question: str|None = None
    sub_question_1: str|None = None
    option_a: str|None = None
    option_b: str|None = None
    sub_question_2: str|None = None
    option_c: str|None = None
    option_d: str|None = None


class _Answers(BaseModel):
    option_a: bool|None = None 
    option_b: bool|None = None 
    option_c: bool|None = None 
    option_d: bool|None = None


class _OutputData(BaseModel):
    # Is filled bit by bit
    audio_file_name:str|None = None
    pic_file_name:str|None = None
    texts: _Texts = _Texts()
    answers: _Answers = _Answers()


class _SectionData(BaseModel):
    timestamps: _SectionTimestamps
    parts_boxes: _PartsBoxes
    question_ss_path: Path
    answer_ss_path: Path
    
    output_data: _OutputData = _OutputData() #Not an issue that it is mutable


    @classmethod
    def init_sections_data(
        cls,
        video_ts_path: Path,
        video_org_types_df: pd.DataFrame,
        video_ss_folder: Path,
        parts_boxes_types: dict[str, _PartsBoxes]
    ) -> dict[int, Self]:
        
        sections_data:dict[int, Self] = {}
        
        video_ts_df = pd.read_csv(video_ts_path, index_col="section")

        # Get screenshots paths
        questions_ss_path:dict[int,Path] = {}
        answers_ss_path:dict[int,Path] = {}
        for ss_path in video_ss_folder.iterdir():
            ss_name = ss_path.stem
            section_id = int(ss_name[4:6]) #002_04_question -> 4
            
            if "question" in ss_path.stem:
                questions_ss_path[section_id] = ss_path
                
            elif "answer" in ss_path.stem:
                answers_ss_path[section_id] = ss_path
            
            else:
                raise Exception(f"Unhandled screenshot name: {ss_name}")
        
        # Separate data by video section
        for section_id, ts_series in video_ts_df.iterrows():
            section_id = int(section_id) #type: ignore
            
            # Filter section without org type or screenshot
            if section_id not in video_org_types_df.index:
                continue
            if section_id not in questions_ss_path.keys():
                continue
            if section_id not in answers_ss_path.keys():
                continue
            
            section_org_type:str = video_org_types_df.loc[section_id, "org_type"] #type: ignore
            
            section_data = cls(
                timestamps=_SectionTimestamps(**ts_series.to_dict()), #type: ignore
                parts_boxes=parts_boxes_types[section_org_type],
                question_ss_path=questions_ss_path[section_id],
                answer_ss_path=answers_ss_path[section_id],
            )
            
            sections_data[section_id] = section_data
            
        return sections_data


class _VideoData(BaseModel):
    video_path: Path
    playlist_id: int
    sections_data: dict[int, _SectionData]
    
        
    @classmethod
    def init_videos_data(
        cls,
        videos_folder: Path,
        timestamps_folder:Path,
        ss_folder:Path,
        org_types_path:Path,
        parts_boxes_path:Path,
    ) -> dict[str, Self]:
        
        videos_data:dict[str, Self] = {}
        
        video_paths = [video_path for video_path in videos_folder.iterdir() if video_path.suffix == ".mp4"]
        
        # Check what videos have input files
        ts_paths = {ts_path.stem: ts_path for ts_path in timestamps_folder.iterdir()}
        
        org_types_df = pd.read_csv(org_types_path).set_index(["video_name", "video_section"])
        videos_with_org_types = set(org_types_df.index.get_level_values("video_name"))
        
        ss_videos_folders = {path.name: path for path in ss_folder.iterdir() if path.is_dir()}
        
        with open(parts_boxes_path) as f:
            parts_boxes_types_json:dict[str, dict] = json.load(f)
            parts_boxes_types = {org_type: _PartsBoxes(**data) for org_type, data in parts_boxes_types_json.items()}
        
        
        for video_path in  video_paths:
            video_name = video_path.stem
            playlist_id = int(video_name[0:3]) #003_Test_code_de_la_route_Series_3_-_10_questions -> "003" -> 3
            
            # Filter videos with no timestamps, org type or screenshots made
            if video_name not in ts_paths.keys():
                continue
            if video_name not in videos_with_org_types:
                continue
            if video_name not in ss_videos_folders.keys():
                continue
            
            # Read input files
            video_ts_path = ts_paths[video_name]
            
            video_org_types_df:pd.DataFrame = org_types_df.loc[video_name, :] #type: ignore
        
            video_ss_folder = ss_videos_folders[video_name]
            
            sections_data = _SectionData.init_sections_data(
                video_ts_path,
                video_org_types_df,
                video_ss_folder,
                parts_boxes_types,
            )
            
            # Filter videos that somehow have no section with necessary inputs
            if len(sections_data) == 0:
                continue
            
            videos_data[video_name] = cls(
                video_path=video_path,
                playlist_id=playlist_id,
                sections_data=sections_data,
            )

        return videos_data



class AnkiDataCreator:
    # Different greens are used for different videos
    greens = [
        (0, 171, 148), #00ab93
        (17, 233, 135), #11e987
        (21, 214, 149), #15d695
    ]
    
    anki_media_folder:Path
    deck_data_path: Path
    videos_data: dict[str, _VideoData]
    ocr_reader: easyocr.Reader
    debug: bool
    

    def __init__(
        self,
        videos_folder: Path,
        timestamps_folder:Path,
        ss_folder:Path,
        org_types_path:Path,
        parts_boxes_path:Path,
        
        anki_media_folder: Path,
        deck_data_path: Path,
        debug: bool = False,
        debug_folder: Path|None = None
    ):
        self.anki_media_folder = anki_media_folder
        self.deck_data_path = deck_data_path
        self.debug = debug
        
        if debug_folder is None:
            self.debug_folder = Path("debug", "anki_data_creator")
        else:
            self.debug_folder = debug_folder
        self.debug_folder.mkdir(parents=True, exist_ok=True)
        
        self.videos_data = _VideoData.init_videos_data(
            videos_folder,
            timestamps_folder,
            ss_folder,
            org_types_path,
            parts_boxes_path,
        )
        
        self.ocr_reader = easyocr.Reader(['fr'])
    
    
    #region Utils
    @staticmethod
    def extract_part(box: _PartBox, im: Image.Image) -> Image.Image:
        return im.crop((box.left, box.top, box.right, box.bottom))
    
    
    def extract_text_from_part(self, part_im: Image.Image) -> str:
        part_im_array = np.array(part_im)
        part_text = " ".join(self.ocr_reader.readtext(part_im_array, detail=0, paragraph=True)) # type: ignore
        return part_text
    
    
    @staticmethod
    def is_color_present_enough(
        image: Image.Image,
        color: tuple[int, int, int],
        max_color_diff_pc:float = 0.10,
        min_px_green_pc: float = 0.10
    ) -> bool:
        """
        A pixel in the image corresponds the given color if the euclidian distance between the two is lower in percentage than max_color_diff_pc.
        The number of validated pixels must be greater in percentage than min_px_green_pc
        
        Args:
            image (Image.Image): Image you want to test
            color (tuple[int, int, int]): Color in RGB space
            max_color_diff_pc (float): number between 0 and 1
            min_px_green_pc (float): number between 0 and 1
            
        Returns:
            True if their is enough pixels close enough to the given color
        """
        
        color_np = np.array(color)
        im_array = np.array(image)
        
        diff_image = im_array - color_np #(500, 500, 3) - (3), numpy broadcasts the vector to (500, 500, 3) automatically
        diff_matrix: np.ndarray = np.linalg.norm(diff_image, axis=2) #(500, 500) #Perfoms a norm on each 3-vector of the (500, 500) matrix
        
        # Max distance is when the difference between colors is (+-255, +-255, +-255)
        # The norm of it is sqrt(255² + 255² + 255²) ~= 442
        # So the difference in % is [color diff] / 442
        diff_perc_matrix = diff_matrix / 442
        validated_px_matrix = (diff_perc_matrix < max_color_diff_pc) #True = the pixel is corresponding to the color
        
        pc_px_validated = validated_px_matrix.mean() #Percentage of pixels corresponding to the color
        are_enough_px_validated = bool(pc_px_validated > min_px_green_pc)
        
        return are_enough_px_validated
    #endregion
    
    
        
    #region Steps    
    def _extract_audios(self):
        if self.debug:
            debug_audios_folder = self.debug_folder / "audios"
            debug_audios_folder.mkdir(parents=True, exist_ok=True)
            
        for video_name, video_data in self.videos_data.items():
            for section_id, section_data in video_data.sections_data.items():
                audio_file_name = f"{video_data.playlist_id:03d}_{section_id:02d}_explaination.mp3"
                output_audio_path = self.anki_media_folder / audio_file_name
                
                start = section_data.timestamps.explaination_start
                end = section_data.timestamps.explaination_end
                
                extract_audio_at(start, end, str(video_data.video_path), str(output_audio_path))
                
                section_data.output_data.audio_file_name = output_audio_path.name
                
                if self.debug:
                    # Copy audio in debug folder
                    debug_audio_file_path: Path = debug_audios_folder / output_audio_path.name                      # type: ignore
                    shutil.copy2(output_audio_path, debug_audio_file_path)
    
    
    def _extract_pictures(self):
        if self.debug:
            debug_pictures_folder = self.debug_folder / "images" / "ss_parts" / "pictures"
            debug_pictures_folder.mkdir(parents=True, exist_ok=True)

        for video_name, video_data in self.videos_data.items():
            for section_id, section_data in video_data.sections_data.items():
                question_ss = Image.open(section_data.question_ss_path)
                picture_box = section_data.parts_boxes.picture
                
                picture_im = self.extract_part(picture_box, question_ss)
                
                pic_file_name = f"{video_data.playlist_id:03d}_{section_id:02d}_picture.png"
                pic_file_path = self.anki_media_folder / pic_file_name
                picture_im.save(pic_file_path)
                print(f"Saved picture file in {pic_file_path}")
                
                section_data.output_data.pic_file_name = pic_file_name
                
                if self.debug:
                    # copy picture in debug folder
                    debug_file_path:Path = debug_pictures_folder / pic_file_name                                        # type: ignore
                    shutil.copy2(pic_file_path, debug_file_path)

                
                
    def _extract_texts(self):
        if self.debug:
            debug_ss_parts_folder = self.debug_folder / "images" / "ss_parts"
        
        # Sometimes easyocr doesn't recognise the dot in "A. " or "B. "...
        options_prefixes = {
            "option_a": ["A. ", "A "],
            "option_b": ["B. ", "B "],
            "option_c": ["C. ", "C "],
            "option_d": ["D. ", "D "],
        }
        
        for video_name, video_data in self.videos_data.items():
            for section_id, section_data in video_data.sections_data.items():
                question_ss = Image.open(section_data.question_ss_path)
                                
                texts_dict: dict[str, str] = {}
                for part_name, box in section_data.parts_boxes:
                    if box is None:
                        # sub_question_1 or sub_question_2
                        continue
                    
                    if part_name == "picture":
                        # No text to extract from the picture
                        continue
                    
                    assert type(box) is _PartBox
                    
                    part_im = self.extract_part(box, question_ss)
                    part_text = self.extract_text_from_part(part_im)
                    print(f"Text extracted: {section_data.question_ss_path.name}, {part_name}")
                    
                    # Remove "A. " or "B. "...
                    if part_name in options_prefixes.keys():
                        for prefix in options_prefixes[part_name]:
                            if part_text.startswith(prefix):
                                # remove prefix from text
                                part_text = part_text[len(prefix):]
                                break
                    
                    texts_dict[part_name] = part_text
                    
                    if self.debug:
                        # save part image in debug folder
                        debug_file_name = f"{video_data.playlist_id:03d}_{section_id:02d}_{part_name}.png"
                        debug_part_folder: Path = debug_ss_parts_folder / part_name                                     #type: ignore
                        debug_part_folder.mkdir(parents=True, exist_ok=True)
                        
                        debug_file_path: Path = debug_part_folder / debug_file_name                                     # type: ignore
                        part_im.save(debug_file_path)

                    
                section_data.output_data.texts = _Texts.model_validate(texts_dict)
                    
    
    def _guess_good_answers(self):
        if self.debug:
            debug_answers_folder = self.debug_folder / "images" / "answers"
        
        for video_name, video_data in self.videos_data.items():
            for section_id, section_data in video_data.sections_data.items():
                answer_ss = Image.open(section_data.answer_ss_path)

                options_boxes = {
                    part_name: box
                    for part_name, box in section_data.parts_boxes
                    if part_name in ("option_a, option_b, option_c, option_d")
                }
                options_good_dict: dict[str, bool] = {}
                for option_name, box in options_boxes.items():
                    assert type(box) is _PartBox
                    
                    option_im = self.extract_part(box, answer_ss)
                    
                    # If the image contains enough green, it's the right answer
                    is_option_good = False
                    for green in self.greens:
                        if self.is_color_present_enough(option_im, green):
                            is_option_good = True
                            break
                    
                    options_good_dict[option_name] = is_option_good
                    
                    if self.debug:
                        debug_option_folder: Path = debug_answers_folder / option_name                                  #type: ignore
                        debug_option_folder.mkdir(parents=True, exist_ok=True)
                        
                        debug_file_name = f"{video_data.playlist_id:03d}_{section_id:02d}_{option_name.replace("option", "answer")}.png"
                        debug_file_path: Path = debug_option_folder / debug_file_name
                        option_im.save(debug_file_path)
                    
                section_data.output_data.answers = _Answers.model_validate(options_good_dict)
                    
    
    def _make_cards_fields(self):
        flat_data = []
        
        for video_name, video_data in self.videos_data.items():
            for section_id, section_data in video_data.sections_data.items():
                card_fields = {}
                
                card_fields["card_id"] = f"{video_data.playlist_id:03d}_{section_id:02d}"
                
                card_fields["picture"] = f"<img src=\"{section_data.output_data.pic_file_name}\">"
                card_fields["audio"] = f"[sound:{section_data.output_data.audio_file_name}]"

                card_fields.update(section_data.output_data.texts.model_dump())

                for option_name, is_correct in section_data.output_data.answers:
                    anki_field_name = f"{option_name[len("option_"):]}_correct" #"option_a" -> "a_correct"
                    is_correct_text = "y" if is_correct else None
                    
                    card_fields[anki_field_name] = is_correct_text
                
                flat_data.append(card_fields)
        
        
        output_df = pd.DataFrame(
            flat_data,
            columns = [
                "card_id",
                "question",
                "sub_question_1", "option_a", "option_b",
                "sub_question_2", "option_c", "option_d",
                "picture",
                "audio",
                "a_correct", "b_correct", "c_correct", "d_correct",
            ]
        )
        
        output_df.to_csv(self.deck_data_path, header=False, index=False)
    #endregion
    
        
    def create_anki_data(self):
        self._extract_audios()
        self._extract_pictures()
        self._extract_texts()
        self._guess_good_answers()
        self._make_cards_fields()