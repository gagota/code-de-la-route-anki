from pathlib import Path
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import pandas as pd
from PIL import Image, ImageTk
import cv2
import threading
import time

from utils import popup_choice, center_window





def _ss_name(video_playlist_nb:int, section_nb:int, ts_type:str):
    return f"{video_playlist_nb:03d}_{section_nb:02d}_{ts_type}.png"




class _ScreenShotMaker:
    ss_made_paths: list[Path]
    
    
    def __init__(
        self,
        video_paths: list[Path],
        ts_paths: list[Path],
        output_ss_folder: Path,
    ):
        self.video_paths = video_paths
        self.ts_paths = ts_paths
        self.output_ss_folder = output_ss_folder
    
    
    def _make_ss_images(self, overwrite_files:bool=False):
        self.ss_made_paths = []
        
        for video_path, ts_path in zip(self.video_paths, self.ts_paths):
            cap = cv2.VideoCapture(video_path)
            ts_df = pd.read_csv(ts_path, index_col="section")
            
            video_name = video_path.stem
            video_playlist_nb = int(video_name[0:3])
            
            video_ss_folder = self.output_ss_folder / video_name
            video_ss_folder.mkdir(parents=True, exist_ok=True)
            
            for section_nb, row in ts_df.iterrows():
                assert isinstance(section_nb, int)
                for ts_type in ("question", "answer"):
                    img_path = video_ss_folder / _ss_name(video_playlist_nb, section_nb, ts_type)
                    if not overwrite_files and img_path.exists():
                        self.ss_made_paths.append(img_path)
                        continue
                    
                    ts_s:float = row[ts_type]
                    ts_ms = ts_s * 1000
                    
                    cap.set(cv2.CAP_PROP_POS_MSEC, ts_ms)
                    _, frame = cap.read()
                    
                    img_array = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(img_array)
                    
                    
                    img.save(img_path)
                    
                    self.ss_made_paths.append(img_path)

    
    def make_screenshots_in_the_background(self):
        threading.Thread(target=(self._make_ss_images)).start()




class _ScreenShotIterator:
    
    video_paths: list[Path]
    ts_paths: list[Path]

    current_video_nb: int
    current_video_path: Path
    current_ts_path: Path
    current_ts_df: pd.DataFrame
    
    current_section_nb: int
    
    ss_maker: _ScreenShotMaker

    
    
    def _set_current_video(self, video_nb:int):
        self.current_video_nb = video_nb
        self.current_video_path = self.video_paths[video_nb]
        self.current_ts_path = self.ts_paths[self.current_video_nb]
        self.current_ts_df = pd.read_csv(self.current_ts_path, index_col="section")

    
    def _set_current_section(self, section_nb:int):
        self.current_section_nb = section_nb
    
    
    def reset_iteration(self):
        self._set_current_video(0)
        self._set_current_section(0)
                
    
    def __init__(
        self,
        video_paths: list[Path],
        ts_paths: list[Path],
        ss_folder: Path,
        ss_maker: _ScreenShotMaker,
    ):
        self.video_paths = video_paths
        self.ts_paths = ts_paths
        self.ss_folder = ss_folder
        self.ss_maker = ss_maker
        
        self.reset_iteration()
    
    
    def wait_screenshot_making(self, ss_path:Path, timeout:float=10):
        start_time = time.time()
        while not ss_path in self.ss_maker.ss_made_paths:
            elapsed_time = time.time() - start_time
            if elapsed_time >= timeout:
                raise Exception("Timeout reached. Screenshot still doesn't exist.")

            time.sleep(0.5)
    

    @property
    def current_screenshot(self) -> Image.Image:
        video_name = self.current_video_path.stem
        video_playlist_nb = int(video_name[0:3])
        
        video_ss_folder = self.ss_folder / video_name
        ss_path = video_ss_folder / _ss_name(video_playlist_nb, self.current_section_nb, "question")
        self.wait_screenshot_making(ss_path)
        
        img = Image.open(ss_path)
        return img


    # region "is_last"/"is_first"
    @property
    def is_last_section(self):
        return self.current_section_nb >= len(self.current_ts_df) - 1


    @property
    def is_last_video(self):
        return self.current_video_nb >= len(self.video_paths) - 1


    @property
    def is_last_screenshot(self):
        return self.is_last_section and self.is_last_video
    
    
    @property
    def is_first_section(self):
        return self.current_section_nb <= 0


    @property
    def is_first_video(self):
        return self.current_video_nb <= 0


    @property
    def is_first_screenshot(self):
        return self.is_first_section and self.is_first_video
    
    
    #endregion


    def next_screenshot(self) -> Image.Image:
        if self.is_last_section:
            if self.is_last_video:
                raise Exception("No next video, last one currently selected")
            
            self._set_current_video(self.current_video_nb + 1)
            self._set_current_section(0)
            
        else:
            self._set_current_section(self.current_section_nb + 1)
            
            
        return self.current_screenshot
    
    
    def previous_screenshot(self) -> Image.Image:
        if self.is_first_section:
            if self.is_first_video:
                raise Exception("No previous video, first one currently selected")
            
            self._set_current_video(self.current_video_nb - 1)
            self._set_current_section(len(self.current_ts_df) - 1)
            
        else:
            self._set_current_section(self.current_section_nb - 1)
            
            
        return self.current_screenshot
        



class _OrgTypeRecorderWindow(tk.Tk):
    _key_codes = {
        "esc": 27,
        "left": 37,
        "right": 39,
        "backspace": 8,
    }

    video_paths: list[Path]
    ts_paths: list[Path]
    output_csv_path: Path

    ss_iter: _ScreenShotIterator
    org_types: list[dict]
    
    image_label: tk.Label
    btn_type1: ttk.Button
    btn_type2: ttk.Button
    
    ss_maker: _ScreenShotMaker

    
    
    def report_callback_exception(self, exc, val, tb): # pyright: ignore[reportIncompatibleMethodOverride]
        # Override
        raise val


    def _show_screenshot(self, screenshot:Image.Image):
        screenshot.thumbnail((800, 600))

        tk_img = ImageTk.PhotoImage(screenshot)
        self.image_label.config(image=tk_img)
        self.image_label.image = tk_img #type: ignore


    def _save_org_types(self):
        pd.DataFrame(self.org_types).to_csv(self.output_csv_path, index=False)            
        print(f"org types saved to {self.output_csv_path}")


    def _safe_close(self):        
        self.quit()
        self.destroy()


    def go_to_next_image(self):
        if self.ss_iter.is_last_screenshot:
            self._save_org_types()
            self._safe_close()
            return
        
        screenshot = self.ss_iter.next_screenshot()
        self._show_screenshot(screenshot)
    
    
    def go_to_previous_image(self):
        if self.ss_iter.is_first_screenshot:
            raise Exception("No previous screenshot")
        
        screenshot = self.ss_iter.previous_screenshot()
        self._show_screenshot(screenshot)


    def record_choice(self, choice: str):
        video_name = self.ss_iter.current_video_path.stem
        data = {
            "video_name": video_name,
            "video_section": self.ss_iter.current_section_nb, #The parts organization stays the same for the question and the answer
            "org_type": choice,
        }
        
        assert(isinstance(self.org_types, list))
        self.org_types.append(data)
        print(f"choice {repr(choice)} saved for {repr(video_name)}")
        
        
        
        self.go_to_next_image()


    def _create_window(self):        
        self.image_label = tk.Label(self)
        self.image_label.pack(pady=10, anchor="n")
        
        button_frame = ttk.Frame(self)
        button_frame.pack(pady=10)

        self.btn_type1 = ttk.Button(
            button_frame, text="Sans sous-questions",
            state="disabled"
        )
        self.btn_type1.pack(side="left", padx=10)

        self.btn_type2 = ttk.Button(
            button_frame, text="Avec sous-questions",
            state="disabled"
        )
        self.btn_type2.pack(side="left", padx=10)


        self.focus_force()
        
        def on_closing():
            if messagebox.askokcancel("Quit", "Do you want to quit?"):
                self._safe_close()
                raise Exception("User closed the tkinter window")
                
        self.protocol("WM_DELETE_WINDOW", on_closing)

        center_window(self)

    
    def __init__(
        self,
        
        video_paths: list[Path],
        ts_paths: list[Path],
        output_ss_folder: Path,
        output_csv_path: Path,
                
        screenName: str | None = None,
        baseName: str | None = None,
        className: str = "Tk",
        useTk: bool = True,
        sync: bool = False,
        use: str | None = None
    ) -> None:
        super().__init__(screenName, baseName, className, useTk, sync, use)

        self.video_paths = video_paths
        self.ts_paths = ts_paths
        self.output_ss_folder = output_ss_folder
        self.output_csv_path = output_csv_path
        
        self.ss_maker = _ScreenShotMaker(video_paths, ts_paths, output_ss_folder)
        self.ss_iter = _ScreenShotIterator(video_paths, ts_paths, output_ss_folder, self.ss_maker)
        self.org_types = []
        self.ss_made_paths = []
        
        self._create_window()
        
        
    def _try_delete_last_record(self):
        if len(self.org_types) == 0:
            print("No record to delete")
            return
        
        poped_record = self.org_types.pop()
        print("Deleted last record :")
        print(poped_record)
        
        self.go_to_previous_image()
            
    
    def _activate_commands(self):
        self.btn_type1["command"] = lambda: self.record_choice("no_sub-questions")
        self.btn_type1["state"] = "normal"
        
        self.btn_type2["command"] = lambda: self.record_choice("sub-questions")
        self.btn_type2["state"] = "normal"
        
        def on_key_press(event: tk.Event):
            if event.keycode == self._key_codes["left"]:
                self.record_choice("no_sub-questions")
                
            elif event.keycode == self._key_codes["right"]:
                self.record_choice("sub-questions")
                        
            elif event.keycode == self._key_codes["backspace"]:
                self._try_delete_last_record()
                
                
        self.unbind_all("<Key>")
        self.bind("<Key>", on_key_press)

    
    def start_recording_session(self):
        self.ss_maker.make_screenshots_in_the_background()
    
        self.org_types = []
        
        self._show_screenshot(self.ss_iter.current_screenshot)

        self._activate_commands()




class OrgTypeRecorder:
    
    def __init__(
        self,
        videos_folder:Path,
        timestamps_folder:Path,
        output_ss_folder:Path,
        output_csv_path:Path,
    ):
        self.videos_folder = videos_folder
        self.timestamps_folder = timestamps_folder
        self.output_ss_folder = output_ss_folder
        self.output_csv_path = output_csv_path

    
    def record_org_type_for_all_videos(self):
        all_video_paths = [path for path in self.videos_folder.iterdir() if path.suffix == ".mp4"]

        # Select videos to create timestamps for
        options = {"All videos": 0, "Select videos": 1}
        user_choice = popup_choice("Record parts organization types for all videos or select the videos?", options)

        if user_choice == options["All videos"]:
            print("All videos selected")
            selected_video_paths = all_video_paths.copy()
        else: #user_choice == options["Select videos"]
            #TODO
            raise NotImplementedError()
        
        # Filter only those with timestamps recorded
        ts_files_names = [path.stem for path in self.timestamps_folder.iterdir()]
        selected_video_paths = [video_path for video_path in selected_video_paths if video_path.stem in ts_files_names]
                
        selected_videos_ts_paths = [self.timestamps_folder / f"{video_path.stem}.csv" for video_path in selected_video_paths]        
        
        recorder_window = _OrgTypeRecorderWindow(
            selected_video_paths,
            selected_videos_ts_paths,
            self.output_ss_folder,
            self.output_csv_path,
        )
        recorder_window.start_recording_session()
        recorder_window.mainloop()
        
        #TODO: save records