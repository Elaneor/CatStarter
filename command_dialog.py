import ntpath
import tkinter as tk
from tkinter import ttk, messagebox, filedialog


def enable_ctrl_v(widget):
    def on_keypress(event):
        if not event.state & 0x4 or event.state & 0x8:
            return None
        key = event.keycode
        try:
            if key == 65:
                widget.selection_range(0, tk.END)
                widget.icursor(tk.END)
            elif key in (67, 88):
                if widget.selection_present():
                    value = widget.get()[widget.index("sel.first"):widget.index("sel.last")]
                    widget.clipboard_clear()
                    widget.clipboard_append(value)
                    if key == 88:
                        widget.delete("sel.first", "sel.last")
            elif key == 86:
                value = widget.clipboard_get()
                if widget.selection_present():
                    widget.delete("sel.first", "sel.last")
                widget.insert(tk.INSERT, value)
            else:
                return None
        except tk.TclError:
            pass
        return "break"

    widget.bind("<KeyPress>", on_keypress, add="+")


def derive_workdir(command, command_type):
    path = command.strip().strip('"')
    if command_type == "url" or "://" in path or not path:
        return ""
    if not ntpath.isabs(path):
        return ""
    if command_type == "folder":
        return path
    return ntpath.dirname(path)


def open_command_dialog(master, center_window, command_data=None, on_save=None):
    dialog = tk.Toplevel(master)
    dialog.title("Свойства команды")
    dialog.transient(master)
    dialog.grab_set()
    dialog.resizable(False, False)

    center_window(master, dialog, 650, 240)

    data = command_data.copy() if command_data else {}

    name_var = tk.StringVar(value=data.get("name", ""))
    type_var = tk.StringVar(value=data.get("command_type", "program"))
    command_var = tk.StringVar(value=data.get("command", ""))
    parameters_var = tk.StringVar(value=data.get("parameters", ""))
    workdir_var = tk.StringVar(value=data.get("workdir", ""))

    frame = ttk.Frame(dialog, padding=10)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Наименование:").grid(row=0, column=0, sticky="w", pady=3)
    entry_name = ttk.Entry(frame, textvariable=name_var)
    entry_name.grid(row=0, column=1, sticky="ew", pady=3, columnspan=2)
    enable_ctrl_v(entry_name)
    
    ttk.Label(frame, text="Тип:").grid(row=1, column=0, sticky="w", pady=3)
    
    ttk.Combobox(
        frame,
        textvariable=type_var,
        values=["program", "folder", "document", "script", "url"],
        state="readonly"
    ).grid(row=1, column=1, sticky="ew", pady=3, columnspan=2)

    ttk.Label(frame, text="Команда:").grid(row=2, column=0, sticky="w", pady=3)
    entry_command = ttk.Entry(frame, textvariable=command_var)
    entry_command.grid(row=2, column=1, sticky="ew", pady=3)
    enable_ctrl_v(entry_command)

    ttk.Label(frame, text="Параметры:").grid(row=3, column=0, sticky="w", pady=3)
    entry_parameters = ttk.Entry(frame, textvariable=parameters_var)
    entry_parameters.grid(row=3, column=1, sticky="ew", pady=3, columnspan=2)
    enable_ctrl_v(entry_parameters)
    
    
    ttk.Label(frame, text="Рабочий каталог:").grid(row=4, column=0, sticky="w", pady=3)
    entry_workdir = ttk.Entry(frame, textvariable=workdir_var)
    entry_workdir.grid(row=4, column=1, sticky="ew", pady=3)
    enable_ctrl_v(entry_workdir)
    
    def sync_workdir():
        derived = derive_workdir(command_var.get(), type_var.get())
        if derived:
            workdir_var.set(derived)

    def choose_command():
        if type_var.get() == "url":
            return
        if type_var.get() == "folder":
            selected = filedialog.askdirectory(parent=dialog)
        else:
            selected = filedialog.askopenfilename(parent=dialog)
        if selected:
            command_var.set(ntpath.normpath(selected))
            command_changed()

    def choose_workdir():
        selected = filedialog.askdirectory(parent=dialog)
        if selected:
            workdir_var.set(ntpath.normpath(selected))

    choose_button = ttk.Button(frame, text="…", width=3, command=choose_command)
    choose_button.grid(row=2, column=2, padx=(5, 0), pady=3)
    ttk.Button(frame, text="…", width=3, command=choose_workdir).grid(
        row=4, column=2, padx=(5, 0), pady=3
    )

    last_command = [command_var.get()]

    def command_changed(event=None):
        current = command_var.get()
        if current != last_command[0]:
            sync_workdir()
            last_command[0] = current

    def update_type(*args):
        choose_button.configure(state="disabled" if type_var.get() == "url" else "normal")

    type_var.trace_add("write", update_type)
    update_type()
    entry_command.bind("<FocusOut>", command_changed, add="+")
    entry_command.bind("<KeyRelease>", lambda event: command_changed() if event.state & 0x4 and event.keycode == 86 else None, add="+")

    frame.columnconfigure(1, weight=1)

    button_frame = ttk.Frame(dialog)
    button_frame.pack(fill="x", padx=10, pady=(0, 10))

    def apply():
        command_changed()
        result = {
            "type": "command",
            "name": name_var.get().strip(),
            "command_type": type_var.get().strip(),
            "command": command_var.get().strip(),
            "parameters": parameters_var.get().strip(),
            "workdir": workdir_var.get().strip()
        }

        if not result["name"]:
            messagebox.showinfo("Свойства команды", "Введите наименование.")
            return

        if on_save:
            on_save(result)

        dialog.destroy()

    ttk.Button(button_frame, text="Отмена", command=dialog.destroy).pack(side="right")
    ttk.Button(button_frame, text="Применить", command=apply).pack(side="right", padx=(0, 6))
