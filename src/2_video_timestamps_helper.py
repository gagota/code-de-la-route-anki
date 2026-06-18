import vlc
import keyboard
from pathlib import Path
import pandas as pd
import tkinter as tk
import sys





def validate_input(msg: str, valid_choices: set[str], default:str|None = None, case_sensitive:bool = True) -> str:
    if not case_sensitive:
        valid_choices = {value.lower() for value in valid_choices}
    
    valid_inputs = valid_choices.copy()
    
    if default is not None:
        if not case_sensitive:
            default = default.lower()
        
        if default not in valid_choices:
            raise Exception(f"default input ({repr(default)}) not in valid choices ({repr(valid_choices)})")


        valid_inputs.add("")
        err_msg = f"Please select a value in [{", ".join(valid_inputs)}], or leave blank for {default}: "
    else:
        err_msg = f"Please select a value in [{", ".join(valid_inputs)}]: "
        
    
    input_ = input(msg)
    while input_.lower() not in valid_inputs:
        input_ = input(err_msg)

    if input_ == "":
        assert(isinstance(default, str))
        choice = default
    else:
        choice = input_


    return choice




videos_folder = Path("assets", "videos")
all_video_paths = [path for path in videos_folder.iterdir() if path.suffix == ".mp4"]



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
    raise Exception("Not implemented")



def add_timestamp(type: str, player: vlc.MediaPlayer, timestamps: list[dict]):
    milliseconds = player.get_time()
    seconds = milliseconds/1000
    
    timestamp_infos = {
        "type": type,
        "seconds": seconds,
    }
    timestamps.append(timestamp_infos)
    
    print(f"Saved timestamp {seconds}s in type {repr(type)}")


def remove_last_timestamp(timestamps: list[dict]):
    removed_ts = timestamps.pop()
    print(f"Removed timestamp of type {removed_ts["type"]} at {removed_ts["seconds"]}")


def stop_video(player: vlc.MediaPlayer, root: tk.Tk):
    player.stop()
    root.quit()
    root.destroy()


def check_timestamps_validity(ts_df: pd.DataFrame, is_sorted: bool = False) -> tuple[bool, dict|None]:
    if ts_df.empty:
        return False, {"empty_dataframe": True}
    
    ts_df = ts_df.copy()
    
    ts_types_order = ("question", "explaination_start", "answer", "explaination_end")
    nb_types = len(ts_types_order)

    if not is_sorted:
        ts_df = ts_df.sort_values("seconds").reset_index(drop=True)

    ts_df["expected"] = ts_df.index.map(lambda id: ts_types_order[id % nb_types])
    ts_df["is_expected"] = ts_df["type"] == ts_df["expected"]
    is_all_expected = bool(ts_df["is_expected"].all())

    if not is_all_expected:
        unexpected_timestamps = ts_df[~ts_df["is_expected"]]
        return False, {"unexpected_timestamps": unexpected_timestamps}

    if len(ts_df) % nb_types != 0:
        last_cycle_last_type_id = (len(ts_df) % nb_types) - 1
        missing_types_ids = range(last_cycle_last_type_id + 1, nb_types)
        missing_types = [ts_types_order[i] for i in missing_types_ids]
        return False, {"missing_types": missing_types}
    
    return True, None




# For each video selected, help create timestamps
timestamps_folder = Path("configs", "timestamps")
for video_path in selected_video_paths:
    video_name = video_path.stem
    print(f"Making timestamps for {repr(video_name)}")

    output_path = timestamps_folder / f"{video_name}.csv"
    if output_path.exists():
        choice = validate_input(
            "Timestamps for this video already exist. Do you want to proceed anyway ? [Y|n]: ",
            valid_choices={"y", "n"}, default="y",
            case_sensitive=True
        )
        if choice == "n":
            print("Going to next video")
            continue

    try_again = True
    while try_again:
        # 1. Play the video
        root = tk.Tk()
        player_frame = tk.Frame(root, width=640, height=360, bg="black")
        player_frame.pack(anchor="n")

        player: vlc.MediaPlayer = vlc.MediaPlayer(video_path) # type: ignore
        if sys.platform.startswith("linux"):
            player.set_xwindow(player_frame.winfo_id())
        elif sys.platform == "win32":
            player.set_hwnd(player_frame.winfo_id())
        elif sys.platform == "darwin":
            player.set_nsobject(player_frame.winfo_id())
        player.play()


        # 2. Bind keyboard keys to controls
        print("=== Contrôles ===")
        print("  ESPACE        : pause / lecture")
        print("  1 / 2 / 3 / 4 : enregistrer un timestamp")
        print("  ← →           : reculer / avancer de 5 secondes")
        print("  BACKSPACE     : supprimer le dernier timestamp enregistré")
        print("  S             : sauvegarder et quitter")
        print("  Q             : quitter sans sauvegarder")





        timestamps:list[dict] = []



        
        def on_press(event, player, timestamps, root):
            key_codes = {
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
            
            if event.keycode == key_codes["space"]:
                player.pause()
                
            elif event.keycode == key_codes["left"]:
                player.set_time(max(0, player.get_time() - 2500))
                
            elif event.keycode == key_codes["right"]:
                player.set_time(player.get_time() + 2500)
            
            elif event.keycode == key_codes["1"]:
                add_timestamp("question", player, timestamps)
            
            elif event.keycode == key_codes["2"]:
                add_timestamp("explaination_start", player, timestamps)
            
            elif event.keycode == key_codes["3"]:
                add_timestamp("answer", player, timestamps)
            
            elif event.keycode == key_codes["4"]:
                add_timestamp("explaination_end", player, timestamps)
            
            elif event.keycode == key_codes["backspace"]:
                remove_last_timestamp(timestamps)
            
            elif event.keycode == key_codes["esc"]:
                stop_video(player, root)
            
        
        root.bind('<Key>', lambda event:on_press(event, player, timestamps, root))

        #region with keyboard
        # key_codes = {
        #     # Found with ./key_code_helper.py
        #     "space": 57,
        #     "esc": 1,
        #     "left": 75,
        #     "right": 77,
        #     "1": 2,
        #     "2": 3,
        #     "3": 4,
        #     "4": 5,
        #     "backspace": 14,
        # }

        # keyboard.on_press_key(key_codes["space"], lambda _: player.pause())
        # keyboard.on_press_key(key_codes["left"], lambda _: player.set_time(max(0, player.get_time() - 2500)))
        # keyboard.on_press_key(key_codes["right"], lambda _: player.set_time(player.get_time() + 2500))
        # keyboard.on_press_key(key_codes["1"], lambda _: add_timestamp("question", player, timestamps))
        # keyboard.on_press_key(key_codes["2"], lambda _: add_timestamp("explaination_start", player, timestamps))
        # keyboard.on_press_key(key_codes["3"], lambda _: add_timestamp("answer", player, timestamps))
        # keyboard.on_press_key(key_codes["4"], lambda _: add_timestamp("explaination_end", player, timestamps))
        # keyboard.on_press_key(key_codes["backspace"], lambda _: remove_last_timestamp(timestamps))
        # keyboard.on_press_key(key_codes["esc"], lambda _: stop_video(player, root))
        #endregion

        root.mainloop()
        # keyboard.unhook_all()


        # 3. Check timestamps validity and save them
        ts_df = pd.DataFrame(timestamps, columns=["type", "seconds"])
        ts_df = ts_df.sort_values("seconds").reset_index(drop=True)
        
        is_valid, invalid_reason = check_timestamps_validity(ts_df, is_sorted=True)
        
        if is_valid:
            try_again = False
            
            ts_df["section"] = (ts_df["type"] == "question").cumsum()
            ts_df["section"] = ts_df["section"] - 1 #To begin at 0
            
            # pivot df
            ts_df_pivoted = ts_df.pivot(index="section", columns="type", values="seconds")
            
            # ask user if ok with timestamps
            # choice = validate_input(
            #     msg=f"Save timestamps? [Y|n]",
            #     valid_choices={"y", "n"}, default="y",
            #     case_sensitive=False
            # )
            # TODO
            
            # Save timestamps to csv
            ts_df_pivoted.to_csv(output_path)
            print(f"timestamps saved to {output_path}")
        
        else:
            assert(isinstance(invalid_reason, dict))
            print("Invalid timestamps. Reasons:")
            for key, value in invalid_reason.items():
                print(f"{key}:")
                print(value)

            choice = validate_input(
                msg="Retry making timestamps ? [Y|n]: ",
                valid_choices={"y", "n"}, default="y",
                case_sensitive=False
            )
            if choice.lower() == "y":
                print("Making timestamps again")
                try_again = True
            else:
                print("Skipping this video")
                try_again = False

    

    
    
    
    
    
    
    
    
    # # 3. Save timestamps
    # json_data_path = Path("configs", "timestamps.json")

    # # 3.a. Read existing json file
    # if json_data_path.exists():
    #     with open(json_data_path, encoding="utf-8") as f:
    #         json_data = json.load(f)
    # else:
    #     json_data = {}

    # # 3.b. Update data
    # video_name = video_path.stem
    # json_data[video_name] = timestamps

    # # 3.c. Write updated json data to file
    # with open(json_data_path, "w", encoding="utf-8") as f:
    #     json.dump(json_data, f, indent=3, ensure_ascii=False)
    #     print(f"Timestamps saved for {repr(video_name)} in {json_data_path}")
    
    
    
    
    
    
        
    
    #TODO: show the timestamps created, and let the user choose not to save
    #TODO: check at the beginning of the program that all paths needed exist
    #TODO: check timestamps validity + put timestamps in the form of a dataframe
    #TODO: show a visual representation of where the timestamps are in the video in tkinter