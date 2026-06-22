import tkinter as tk
from tkinter import ttk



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

