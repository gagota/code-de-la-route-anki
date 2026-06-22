from pathlib import Path
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import sys
import vlc
import pandas as pd

from utils import center_window





class InvalidTimestamps(Exception):
    def __init__(
        self,
        invalid_reason: dict,
        *args: object
    ) -> None:
        self.invalid_reason = invalid_reason
        
        super().__init__(*args)



class _TsRecorderWindow(tk.Tk):
    #TODO: show a visual representation of where the timestamps are in the video in tkinter
    
    _key_codes = {
        "space": 32,
        "esc": 27,
        "left": 37,
        "right": 39,
        "1": 49,
        "2": 50,
        "3": 51,
        "4": 52,
        "backspace": 8,
    }
    _ts_types_order = ("question", "explaination_start", "answer", "explaination_end")

    _player: vlc.MediaPlayer|None
    _player_frame: tk.Frame
    _timestamps_folder: Path
    
    _current_ts_output_path: Path|None
    
    
    def report_callback_exception(self, exc, val, tb): # pyright: ignore[reportIncompatibleMethodOverride]
        raise val
    
    
    def _safe_close(self):
        if isinstance(self._player, vlc.MediaPlayer):
            self._player.stop()
        
        self.quit()
        self.destroy()
        

    def _create_window(self):
        self._player_frame = tk.Frame(self, width=640, height=360, bg="black")
        self._player_frame.pack(anchor="n")

        self.focus_force()
        
        def on_closing():
            if messagebox.askokcancel("Quit", "Do you want to quit?"):
                self._safe_close()
                raise Exception("User closed the tkinter window")
                
        self.protocol("WM_DELETE_WINDOW", on_closing)

        center_window(self)

    
    def __init__(
        self,
        
        timestamps_folder: Path,
        
        screenName: str | None = None,
        baseName: str | None = None,
        className: str = "Tk",
        useTk: bool = True,
        sync: bool = False,
        use: str | None = None
    ) -> None:
        super().__init__(screenName, baseName, className, useTk, sync, use)

        self._timestamps_folder = timestamps_folder

        self._player = None
        self._current_ts_output_path = None
        
        self._create_window()


    @classmethod
    def _check_timestamps_validity(cls, ts_df: pd.DataFrame, is_sorted: bool = False) -> tuple[bool, dict|None]:
        if ts_df.empty:
            return False, {"empty_dataframe": True}
        
        ts_df = ts_df.copy()
        
        nb_types = len(cls._ts_types_order)

        if not is_sorted:
            ts_df = ts_df.sort_values("seconds").reset_index(drop=True)

        ts_df["expected"] = ts_df.index.map(lambda id: cls._ts_types_order[id % nb_types])
        ts_df["is_expected"] = ts_df["type"] == ts_df["expected"]
        is_all_expected = bool(ts_df["is_expected"].all())

        if not is_all_expected:
            unexpected_timestamps = ts_df[~ts_df["is_expected"]]
            return False, {"unexpected_timestamps": unexpected_timestamps}

        if len(ts_df) % nb_types != 0:
            last_cycle_last_type_id = (len(ts_df) % nb_types) - 1
            missing_types_ids = range(last_cycle_last_type_id + 1, nb_types)
            missing_types = [cls._ts_types_order[i] for i in missing_types_ids]
            return False, {"missing_types_on_last_section": missing_types}
        
        return True, None


    def _save_timestamps(self, video_timestamps:list[dict[str,str|float]]):
        ts_df = pd.DataFrame(video_timestamps, columns=["type", "seconds"])
        ts_df = ts_df.sort_values("seconds").reset_index(drop=True)

        is_valid, invalid_reason = self._check_timestamps_validity(ts_df, is_sorted=True)

        if not is_valid:
            assert(isinstance(invalid_reason, dict))
            raise InvalidTimestamps(invalid_reason)

        ts_df["section"] = (ts_df["type"] == "question").cumsum()
        ts_df["section"] = ts_df["section"] - 1 #To begin at 0
        
        # pivot df
        ts_df_pivoted = ts_df.pivot(index="section", columns="type", values="seconds")
        
        # TODO: ask user if ok with timestamps
        
        # Save timestamps to csv
        ts_df_pivoted.to_csv(self._current_ts_output_path)
        print(f"timestamps saved to {self._current_ts_output_path}")
        

    def _stop_recording_ts(self):
        assert(isinstance(self._player, vlc.MediaPlayer))
        self._player.stop()
        
        self.unbind_all("<Key>")


    def _start_recording_ts(self):
        # 2. Bind keyboard keys to controls
        print("=== Contrôles ===")
        print("  ESPACE        : pause / lecture")
        print("  1 / 2 / 3 / 4 : enregistrer un timestamp")
        print("  ← →           : reculer / avancer de 5 secondes")
        print("  BACKSPACE     : supprimer le dernier timestamp enregistré")
        print("  S             : sauvegarder et quitter")
        print("  Q             : quitter sans sauvegarder")
        
        assert(isinstance(self._player, vlc.MediaPlayer))
        self._player.play()
        
        video_timestamps:list[dict[str,str|float]] = []
        
        
        def _record_timestamp(ts_type: str):
            assert(isinstance(self._player, vlc.MediaPlayer))
            milliseconds = self._player.get_time()
            seconds = milliseconds/1000

            ts_infos = {
                "type": ts_type,
                "seconds": seconds,
            }
            video_timestamps.append(ts_infos)
            
            print(f"Saved {repr(ts_type)} timestamp at {seconds}s")


        def _delete_last_timestamp():
            removed_ts = video_timestamps.pop()
            print(f"Removed timestamp {removed_ts["type"]} at {removed_ts["seconds"]}")
        
        
        def _save_and_quit():
            self._save_timestamps(video_timestamps)
            self._safe_close()
            
        
        def _try_end_session():
            self._stop_recording_ts()

            try:
                _save_and_quit()
                
            except InvalidTimestamps as e:
                print("Invalid timestamps. Reasons:")
                for reason, detail in e.invalid_reason.items():
                    print(f"{reason}:")
                    print(detail)

                choice = validate_input(
                    msg="Retry making timestamps ? [Y|n]: ",
                    valid_choices={"y", "n"}, default="y",
                    case_sensitive=False
                )
                if choice.lower() == "y":
                    print("Making timestamps again")
                    self._start_recording_ts()
                    
                else:
                    print("Skipping this video")
                    self._safe_close()
        
        
        def on_key_press(event: tk.Event):
            assert(isinstance(self._player, vlc.MediaPlayer))
            if event.keycode == self._key_codes["space"]:
                self._player.pause()
                
            elif event.keycode == self._key_codes["left"]:
                self._player.set_time(max(0, self._player.get_time() - 2500))
                
            elif event.keycode == self._key_codes["right"]:
                self._player.set_time(self._player.get_time() + 2500)
            
            elif event.keycode == self._key_codes["1"]:
                _record_timestamp("question")
            
            elif event.keycode == self._key_codes["2"]:
                _record_timestamp("explaination_start")
            
            elif event.keycode == self._key_codes["3"]:
                _record_timestamp("answer")
            
            elif event.keycode == self._key_codes["4"]:
                _record_timestamp("explaination_end")
            
            elif event.keycode == self._key_codes["backspace"]:
                _delete_last_timestamp()
            
            elif event.keycode == self._key_codes["esc"]:
                _try_end_session()
                
                
        self.bind("<Key>", on_key_press)


    def start_record_session(self, video_path:Path):
        self._player = vlc.MediaPlayer(video_path) # type: ignore
        assert(isinstance(self._player, vlc.MediaPlayer))
        
        # Attach player to tk window
        if sys.platform.startswith("linux"):
            self._player.set_xwindow(self._player_frame.winfo_id())
        elif sys.platform == "win32":
            self._player.set_hwnd(self._player_frame.winfo_id())
        elif sys.platform == "darwin":
            self._player.set_nsobject(self._player_frame.winfo_id())
        
        video_name = video_path.stem
        self._current_ts_output_path = self._timestamps_folder / f"{video_name}.csv"
        
        self._start_recording_ts()




class VideoTimestampsRecorder:
    
    def __init__(self, videos_folder:Path, timestamps_folder:Path) -> None:
        self.videos_folder = videos_folder
        self.timestamps_folder = timestamps_folder

        
    def ask_and_record_ts_for_video(self, video_path:Path):
        video_name = video_path.stem
        print(f"Making timestamps for {repr(video_name)}")

        output_path = self.timestamps_folder / f"{video_name}.csv"
        if output_path.exists():
            choice = validate_input(
                "Timestamps for this video already exist. Do you want to proceed anyway ? [Y|n]: ",
                valid_choices={"y", "n"}, default="y",
                case_sensitive=True
            )
            if choice == "n":
                print(f"Cancelling making timestamps for {video_name}")
                return

        window = _TsRecorderWindow(output_path)
        window.start_record_session(video_path)
        window.mainloop()


    def record_ts_for_all_videos(self):
        all_video_paths = [path for path in self.videos_folder.iterdir() if path.suffix == ".mp4"]

        # Select videos to create timestamps for
        choice = validate_input(
            msg="Create timestamps for all videos (1) or select the videos (2) ? (default 1): ",
            valid_choices={"1", "2"}, default="1",
        )

        if choice == "1":
            print("All videos selected")
            selected_video_paths = all_video_paths.copy()
        else: #choice == "2"
            #TODO
            raise NotImplementedError()
        
        for video_path in selected_video_paths:
            self.ask_and_record_ts_for_video(video_path)
