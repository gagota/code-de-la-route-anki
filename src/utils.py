import tkinter as tk
from tkinter import ttk
from pathlib import Path
import time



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


def center_window(window: tk.Tk):
    window.update_idletasks()
    width = window.winfo_width()
    height = window.winfo_height()
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    window.geometry(f"+{x}+{y}")


def popup_choice(msg:str, option_dict:dict[str,int]) -> int:
    root = tk.Tk()
    root.title("Question")
    root.minsize(300, 200)
    root.focus_force()

    ttk.Label(root, text=msg, justify="left", padding=30, background="white", wraplength=300)\
        .pack(fill="both", expand=1)

    buttons_frame = tk.Frame(padx=20, pady=10, background="#f0f0f0")
    buttons_frame.pack(side="top", anchor="e")
    
    choice_id = tk.IntVar()
    
    def return_choice(option_id:int):
        # It's the best way I found to "stick" the value to the button
        
        def worker():
            # Makes "popup_choice" return the value
            choice_id.set(option_id)
            
            root.quit()
            root.destroy()
            
        return worker
        
    for i, (option_label, option_id) in enumerate(option_dict.items()):
        button = ttk.Button(
            buttons_frame,
            text=option_label,
            padding=(20, 0),
            command=return_choice(option_id),
        )
        if i == 0:
            button.focus()
            button.pack(side="left")
        else:
            button.pack(side="left", padx=(10, 0))


    center_window(root)
    root.mainloop()
    
    return choice_id.get()


def wait_for_path_exist(path:str|Path, timeout:int=10):
    if isinstance(path, str):
        path = Path(path)
    
    start_time = time.time()
    while not path.exists():
        elapsed_time = time.time() - start_time
        if elapsed_time >= timeout:
            raise Exception("Timeout reached. File still doesn't exist.")
        
        time.sleep(0.5)


if __name__ == "__main__":
    from tkinter import messagebox
    print(popup_choice("Le message là", {"option 1 ui": 0, "option... euh... 2": 256}))
    # print(messagebox.askquestion("le titre", "le message"))