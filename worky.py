import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

# OPTIONAL CUSTOM ART:
# Put a transparent PNG named "buddy.png" beside worky.py.
# Worky will use it when available and keep the drawn buddy as a fallback.

WINDOW_SIZE = 110
EDGE_MARGIN = 18
BOTTOM_MARGIN = 100
DRAG_THRESHOLD = 5
BUBBLE_DURATION_MS = 5_000

REMINDERS = [
    "Remember to blink!",
    "Time for a sip of water 💧",
    "Unclench your jaw & drop your shoulders",
    "Still with me? Take a quick stretch.",
]

FREQUENCY_PRESETS = {
    "Every 5 seconds (Demo / Focus Sprint)": 5,
    "Every 5 minutes": 5 * 60,
    "Every 15 minutes": 15 * 60,
    "Every 30 minutes": 30 * 60,
}

GROUNDING_STEPS = [
    ("5 things you see", "Look around and name five things you can see."),
    ("4 things you feel", "Notice four things your body can feel."),
    ("3 things you hear", "Pause and listen for three sounds."),
    ("2 things you smell", "Notice two scents, or two things you enjoy smelling."),
    ("1 thing you taste", "Notice one taste, or take a sip of water."),
]


root = tk.Tk()
root.title("Worky with your Buddy")
root.overrideredirect(True)
root.attributes("-topmost", True)

screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()
start_x = screen_width - WINDOW_SIZE - EDGE_MARGIN
start_y = screen_height - WINDOW_SIZE - BOTTOM_MARGIN
root.geometry(f"{WINDOW_SIZE}x{WINDOW_SIZE}+{start_x}+{start_y}")

# Main app state
root.press_x = 0
root.press_y = 0
root.drag_start_x = 0
root.drag_start_y = 0
root.dragging = False

bubble_window = None
bubble_close_timer = None
cycle_timer = None
reminder_index = 0
cycle_count = 0
current_task = ""
reminder_interval_seconds = 15 * 60
fast_demo_mode = tk.BooleanVar(value=False)

manager_window = None
manager_text = None
manager_task_var = None
manager_frequency_var = None
manager_custom_value_var = None
manager_custom_unit_var = None

tool_window = None
tool_timer = None
tool_kind = None
tool_started_at = 0
tool_canvas = None
tool_label = None
tool_button = None


def cancel_timer(timer_id):
    if timer_id is not None:
        try:
            root.after_cancel(timer_id)
        except tk.TclError:
            pass


def close_bubble():
    global bubble_window, bubble_close_timer

    cancel_timer(bubble_close_timer)
    bubble_close_timer = None

    if bubble_window is not None:
        try:
            bubble_window.destroy()
        except tk.TclError:
            pass
        bubble_window = None


def bubble_position(width, height):
    x = root.winfo_x() + WINDOW_SIZE - width
    y = root.winfo_y() - height - 10
    x = max(EDGE_MARGIN, min(x, root.winfo_screenwidth() - width - EDGE_MARGIN))
    y = max(EDGE_MARGIN, y)
    return x, y


def show_message_bubble(message, duration=BUBBLE_DURATION_MS):
    global bubble_window, bubble_close_timer

    close_bubble()

    width, height = 300, 82
    x, y = bubble_position(width, height)

    bubble_window = tk.Toplevel(root)
    bubble_window.overrideredirect(True)
    bubble_window.attributes("-topmost", True)
    bubble_window.geometry(f"{width}x{height}+{x}+{y}")

    frame = tk.Frame(
        bubble_window,
        bg="#FFF3D6",
        highlightbackground="#704A22",
        highlightthickness=2,
    )
    frame.pack(fill="both", expand=True)

    label = tk.Label(
        frame,
        text=message,
        bg="#FFF3D6",
        fg="#25332E",
        font=("TkDefaultFont", 11),
        wraplength=270,
        padx=12,
        pady=10,
    )
    label.pack(fill="both", expand=True)

    for widget in (bubble_window, frame, label):
        widget.bind("<Button-1>", lambda event: close_bubble())

    bubble_close_timer = root.after(duration, close_bubble)


def show_reminder():
    global reminder_index

    if not REMINDERS:
        show_message_bubble("You don't have any reminders yet.")
        return

    message = REMINDERS[reminder_index % len(REMINDERS)]
    reminder_index += 1
    show_message_bubble(message)


def show_task_checkin():
    global bubble_window, bubble_close_timer

    if not current_task:
        return

    close_bubble()

    width, height = 330, 128
    x, y = bubble_position(width, height)

    bubble_window = tk.Toplevel(root)
    bubble_window.overrideredirect(True)
    bubble_window.attributes("-topmost", True)
    bubble_window.geometry(f"{width}x{height}+{x}+{y}")

    frame = tk.Frame(
        bubble_window,
        bg="#FFF3D6",
        highlightbackground="#704A22",
        highlightthickness=2,
    )
    frame.pack(fill="both", expand=True)

    tk.Label(
        frame,
        text=f"Have you completed “{current_task}” yet?",
        bg="#FFF3D6",
        fg="#25332E",
        font=("TkDefaultFont", 11),
        wraplength=300,
        padx=8,
        pady=8,
    ).pack(fill="x")

    buttons = tk.Frame(frame, bg="#FFF3D6")
    buttons.pack(pady=(0, 8))

    tk.Button(
        buttons,
        text="Not yet",
        command=respond_not_yet,
        bg="#D9EDE5",
        fg="#173F35",
        activebackground="#C5E0D5",
        font=("TkDefaultFont", 10),
    ).pack(side="left", padx=6)

    tk.Button(
        buttons,
        text="Done! 🎉",
        command=respond_done,
        bg="#FFD28A",
        fg="#25332E",
        activebackground="#FFC56B",
        font=("TkDefaultFont", 10, "bold"),
    ).pack(side="left", padx=6)

    bubble_close_timer = root.after(BUBBLE_DURATION_MS, close_bubble)


def respond_not_yet():
    show_message_bubble("No rush, take it one step at a time!")


def respond_done():
    global current_task

    completed_task = current_task
    current_task = ""
    show_message_bubble(f"Nice work! You finished: {completed_task} 🎉")


def get_cycle_interval_ms():
    seconds = 5 if fast_demo_mode.get() else reminder_interval_seconds
    return max(1, seconds) * 1000


def cycle_tick():
    global cycle_timer, cycle_count

    cycle_timer = None
    cycle_count += 1

    if current_task and cycle_count % 2 == 0:
        show_task_checkin()
    else:
        show_reminder()

    schedule_cycle()


def schedule_cycle():
    global cycle_timer

    cancel_timer(cycle_timer)
    cycle_timer = root.after(get_cycle_interval_ms(), cycle_tick)


def toggle_fast_demo():
    schedule_cycle()


def ask_for_task():
    global current_task

    answer = simpledialog.askstring(
        "Set Current Task",
        "What task would you like Worky to check in about?",
        initialvalue=current_task,
        parent=root,
    )
    if answer is not None:
        current_task = answer.strip()


def open_manager_from_menu():
    open_reminder_manager()


def set_custom_interval():
    global reminder_interval_seconds

    if manager_custom_value_var is None or manager_custom_unit_var is None:
        return

    try:
        amount = int(manager_custom_value_var.get())
        if amount < 1:
            raise ValueError
    except (ValueError, tk.TclError):
        messagebox.showerror(
            "Invalid interval",
            "Enter a whole number greater than zero.",
            parent=manager_window,
        )
        return

    multiplier = 60 if manager_custom_unit_var.get() == "minutes" else 1
    reminder_interval_seconds = amount * multiplier
    fast_demo_mode.set(False)
    schedule_cycle()


def apply_frequency_choice(event=None):
    global reminder_interval_seconds

    if manager_frequency_var is None:
        return

    choice = manager_frequency_var.get()

    if choice == "Custom":
        return

    if choice in FREQUENCY_PRESETS:
        reminder_interval_seconds = FREQUENCY_PRESETS[choice]
        fast_demo_mode.set(choice.startswith("Every 5 seconds"))
        schedule_cycle()


def add_manager_line():
    if manager_text is None:
        return

    content = manager_text.get("1.0", "end-1c")
    if content and not content.endswith("\n"):
        manager_text.insert("end", "\n")

    manager_text.mark_set("insert", "end-1c")
    manager_text.focus_set()


def delete_selected_line():
    if manager_text is None:
        return

    try:
        selection_start = manager_text.index("sel.first")
        selection_end = manager_text.index("sel.last")
        first_line = int(selection_start.split(".")[0])
        last_line = int(selection_end.split(".")[0])
    except tk.TclError:
        first_line = int(manager_text.index("insert").split(".")[0])
        last_line = first_line

    manager_text.delete(f"{first_line}.0", f"{last_line + 1}.0")
    manager_text.focus_set()


def save_reminder_manager():
    global REMINDERS, current_task, manager_window
    global manager_text, manager_task_var

    if manager_text is None or manager_task_var is None:
        return

    content = manager_text.get("1.0", "end-1c")
    REMINDERS = [line.strip() for line in content.splitlines() if line.strip()]
    current_task = manager_task_var.get().strip()

    window = manager_window
    manager_window = None
    manager_text = None
    manager_task_var = None

    if window is not None:
        window.destroy()

    schedule_cycle()


def close_reminder_manager():
    global manager_window, manager_text, manager_task_var

    window = manager_window
    manager_window = None
    manager_text = None
    manager_task_var = None

    if window is not None:
        window.destroy()


def open_reminder_manager():
    global manager_window, manager_text, manager_task_var
    global manager_frequency_var, manager_custom_value_var, manager_custom_unit_var

    if manager_window is not None:
        try:
            manager_window.lift()
            manager_window.focus_force()
            return
        except tk.TclError:
            manager_window = None

    window = tk.Toplevel(root)
    manager_window = window
    window.title("Reminders, To-Do & Timer Settings")
    window.geometry("440x490")
    window.minsize(420, 460)
    window.configure(bg="#F5F0E8")
    window.attributes("-topmost", True)
    window.protocol("WM_DELETE_WINDOW", close_reminder_manager)

    outer = tk.Frame(window, bg="#F5F0E8", padx=18, pady=14)
    outer.pack(fill="both", expand=True)

    tk.Label(
        outer,
        text="Reminders, To-Do & Timer Settings",
        bg="#F5F0E8",
        fg="#173F35",
        font=("TkDefaultFont", 14, "bold"),
    ).pack(anchor="w")

    tk.Label(
        outer,
        text="One reminder per line:",
        bg="#F5F0E8",
        fg="#25332E",
        font=("TkDefaultFont", 10),
    ).pack(anchor="w", pady=(8, 4))

    text_frame = tk.Frame(outer, bg="#F5F0E8")
    text_frame.pack(fill="both", expand=True)

    manager_text = tk.Text(
        text_frame,
        height=7,
        wrap="word",
        font=("TkDefaultFont", 10),
        bg="white",
        fg="#25332E",
        insertbackground="#25332E",
        padx=8,
        pady=8,
        undo=True,
    )
    scrollbar = ttk.Scrollbar(
        text_frame,
        orient="vertical",
        command=manager_text.yview,
    )
    manager_text.configure(yscrollcommand=scrollbar.set)
    manager_text.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    manager_text.insert("1.0", "\n".join(REMINDERS))

    edit_buttons = tk.Frame(outer, bg="#F5F0E8")
    edit_buttons.pack(fill="x", pady=(6, 8))

    tk.Button(
        edit_buttons,
        text="Add line",
        command=add_manager_line,
        bg="#D9EDE5",
        fg="#173F35",
    ).pack(side="left")

    tk.Button(
        edit_buttons,
        text="Delete selected line",
        command=delete_selected_line,
        bg="#D9EDE5",
        fg="#173F35",
    ).pack(side="left", padx=8)

    tk.Label(
        outer,
        text="Current task for check-ins:",
        bg="#F5F0E8",
        fg="#25332E",
    ).pack(anchor="w")

    manager_task_var = tk.StringVar(value=current_task)
    tk.Entry(
        outer,
        textvariable=manager_task_var,
        bg="white",
        fg="#25332E",
    ).pack(fill="x", pady=(3, 8))

    tk.Label(
        outer,
        text="Reminder and task check-in frequency:",
        bg="#F5F0E8",
        fg="#25332E",
    ).pack(anchor="w")

    current_frequency = (
        "Every 5 seconds (Demo / Focus Sprint)"
        if fast_demo_mode.get()
        else next(
            (
                label
                for label, seconds in FREQUENCY_PRESETS.items()
                if seconds == reminder_interval_seconds
            ),
            "Custom",
        )
    )
    manager_frequency_var = tk.StringVar(value=current_frequency)

    frequency_box = ttk.Combobox(
        outer,
        textvariable=manager_frequency_var,
        values=list(FREQUENCY_PRESETS) + ["Custom"],
        state="readonly",
    )
    frequency_box.pack(fill="x", pady=(3, 5))
    frequency_box.bind("<<ComboboxSelected>>", apply_frequency_choice)

    custom_row = tk.Frame(outer, bg="#F5F0E8")
    custom_row.pack(fill="x")

    tk.Label(
        custom_row,
        text="Custom interval:",
        bg="#F5F0E8",
        fg="#25332E",
    ).pack(side="left")

    manager_custom_value_var = tk.StringVar(value="60")
    manager_custom_unit_var = tk.StringVar(value="seconds")

    tk.Entry(
        custom_row,
        textvariable=manager_custom_value_var,
        width=7,
        bg="white",
        fg="#25332E",
    ).pack(side="left", padx=5)

    ttk.Combobox(
        custom_row,
        textvariable=manager_custom_unit_var,
        values=("seconds", "minutes"),
        state="readonly",
        width=9,
    ).pack(side="left")

    tk.Button(
        custom_row,
        text="Apply",
        command=set_custom_interval,
        bg="#D9EDE5",
        fg="#173F35",
    ).pack(side="left", padx=8)

    footer = tk.Frame(outer, bg="#F5F0E8")
    footer.pack(fill="x", pady=(10, 0))

    tk.Button(
        footer,
        text="Save",
        command=save_reminder_manager,
        bg="#285C4D",
        fg="white",
        activebackground="#204A3E",
    ).pack(side="right")

    tk.Button(
        footer,
        text="Cancel",
        command=close_reminder_manager,
        bg="#E7E2D9",
        fg="#25332E",
    ).pack(side="right", padx=8)


def close_active_tool():
    global tool_window, tool_timer, tool_kind
    global tool_canvas, tool_label, tool_button

    cancel_timer(tool_timer)
    tool_timer = None

    window = tool_window
    tool_window = None
    tool_kind = None
    tool_canvas = None
    tool_label = None
    tool_button = None

    if window is not None:
        try:
            window.destroy()
        except tk.TclError:
            pass

    schedule_cycle()


def prepare_tool_window(title, size="420x380"):
    global tool_window

    if tool_window is not None:
        try:
            tool_window.lift()
            tool_window.focus_force()
            return None
        except tk.TclError:
            close_active_tool()

    cancel_timer(cycle_timer)
    close_bubble()

    width, height = map(int, size.split("x"))
    x = root.winfo_x() + WINDOW_SIZE + 12
    if x + width > root.winfo_screenwidth():
        x = root.winfo_x() - width - 12
    x = max(EDGE_MARGIN, min(x, root.winfo_screenwidth() - width - EDGE_MARGIN))
    y = max(EDGE_MARGIN, min(root.winfo_y() - 60, root.winfo_screenheight() - height - EDGE_MARGIN))

    window = tk.Toplevel(root)
    tool_window = window
    window.title(title)
    window.geometry(f"{width}x{height}+{x}+{y}")
    window.minsize(width, height)
    window.configure(bg="#F5F0E8")
    window.attributes("-topmost", True)
    window.protocol("WM_DELETE_WINDOW", close_active_tool)

    return window


def open_box_breathing():
    global tool_kind, tool_canvas, tool_started_at

    if tool_window is not None:
        if tool_kind == "breathing":
            tool_window.lift()
            tool_window.focus_force()
            return
        close_active_tool()

    window = prepare_tool_window("Box Breathing (4-4-4-4)", "340x380")
    if window is None:
        return

    tool_kind = "breathing"

    tk.Label(
        window,
        text="Box breathing",
        bg="#F5F0E8",
        fg="#173F35",
        font=("TkDefaultFont", 16, "bold"),
    ).pack(pady=(16, 4))

    tk.Label(
        window,
        text="Follow the circle at a comfortable pace.",
        bg="#F5F0E8",
        fg="#25332E",
        font=("TkDefaultFont", 10),
    ).pack()

    tool_canvas = tk.Canvas(
        window,
        width=280,
        height=250,
        bg="#F5F0E8",
        highlightthickness=0,
    )
    tool_canvas.pack(pady=4)

    tk.Button(
        window,
        text="Close",
        command=close_active_tool,
        bg="#D9EDE5",
        fg="#173F35",
    ).pack(pady=(0, 14))

    tool_started_at = root.tk.call("clock", "milliseconds")
    update_breathing_tool()


def update_breathing_tool():
    global tool_timer

    if tool_window is None or tool_kind != "breathing" or tool_canvas is None:
        return

    elapsed = (root.tk.call("clock", "milliseconds") - tool_started_at) % 16_000
    phase_index = int(elapsed // 4_000)
    phase_elapsed = elapsed % 4_000
    phases = [
        ("Inhale... (4s)", "inhale"),
        ("Hold... (4s)", "hold_high"),
        ("Exhale... (4s)", "exhale"),
        ("Hold... (4s)", "hold_low"),
    ]
    cue, phase = phases[phase_index]

    min_radius = 38
    max_radius = 88

    if phase == "inhale":
        radius = min_radius + (max_radius - min_radius) * phase_elapsed / 4_000
    elif phase == "hold_high":
        radius = max_radius
    elif phase == "exhale":
        radius = max_radius - (max_radius - min_radius) * phase_elapsed / 4_000
    else:
        radius = min_radius

    center_x, center_y = 140, 125
    tool_canvas.delete("all")
    tool_canvas.create_oval(
        center_x - radius,
        center_y - radius,
        center_x + radius,
        center_y + radius,
        fill="#B8DED0",
        outline="#285C4D",
        width=3,
    )
    tool_canvas.create_text(
        center_x,
        center_y,
        text=cue,
        fill="#173F35",
        font=("TkDefaultFont", 13, "bold"),
        width=150,
        justify="center",
    )

    tool_timer = root.after(100, update_breathing_tool)


def open_grounding_tool():
    global tool_kind, tool_label, tool_button

    if tool_window is not None:
        if tool_kind == "grounding":
            tool_window.lift()
            tool_window.focus_force()
            return
        close_active_tool()

    window = prepare_tool_window("5-4-3-2-1 Sensory Grounding", "440x360")
    if window is None:
        return

    tool_kind = "grounding"
    step_index = {"value": 0}

    tk.Label(
        window,
        text="5-4-3-2-1 grounding",
        bg="#F5F0E8",
        fg="#173F35",
        font=("TkDefaultFont", 16, "bold"),
    ).pack(pady=(22, 8))

    tk.Label(
        window,
        text="Take your time. You can skip any step that doesn't feel right.",
        bg="#F5F0E8",
        fg="#25332E",
        font=("TkDefaultFont", 10),
        wraplength=380,
    ).pack(padx=20, pady=(0, 18))

    card = tk.Frame(
        window,
        bg="#E4F0EA",
        highlightbackground="#285C4D",
        highlightthickness=1,
        padx=24,
        pady=24,
    )
    card.pack(fill="both", expand=True, padx=24, pady=(0, 14))

    tool_label = tk.Label(
        card,
        text="",
        bg="#E4F0EA",
        fg="#173F35",
        font=("TkDefaultFont", 16, "bold"),
        wraplength=340,
        justify="center",
    )
    tool_label.pack(expand=True)

    def display_step():
        if tool_window is None or tool_kind != "grounding":
            return
        if step_index["value"] < len(GROUNDING_STEPS):
            title, prompt = GROUNDING_STEPS[step_index["value"]]
            tool_label.config(text=f"{title}\n\n{prompt}")
            tool_button.config(text="Next →")
        else:
            tool_label.config(
                text="You made it through the grounding steps.\n\nTake one easy breath and notice how you feel."
            )
            tool_button.config(text="Finish")

    def advance_step():
        if step_index["value"] < len(GROUNDING_STEPS):
            step_index["value"] += 1
            display_step()
        else:
            close_active_tool()

    tool_button = tk.Button(
        window,
        text="Next →",
        command=advance_step,
        bg="#285C4D",
        fg="white",
        activebackground="#204A3E",
        font=("TkDefaultFont", 11, "bold"),
        padx=18,
        pady=6,
    )
    tool_button.pack(pady=(0, 18))

    display_step()


def open_eye_body_reset():
    global tool_kind, tool_canvas, tool_label, tool_started_at

    if tool_window is not None:
        if tool_kind == "reset":
            tool_window.lift()
            tool_window.focus_force()
            return
        close_active_tool()

    window = prepare_tool_window("2-Minute Eye & Body Reset", "440x400")
    if window is None:
        return

    tool_kind = "reset"

    tk.Label(
        window,
        text="2-Minute Eye & Body Reset",
        bg="#F5F0E8",
        fg="#173F35",
        font=("TkDefaultFont", 16, "bold"),
    ).pack(pady=(18, 6))

    tk.Label(
        window,
        text="A gentle screen break. Follow the cue, or just rest.",
        bg="#F5F0E8",
        fg="#25332E",
        font=("TkDefaultFont", 10),
    ).pack(pady=(0, 4))

    tool_canvas = tk.Canvas(
        window,
        width=180,
        height=180,
        bg="#F5F0E8",
        highlightthickness=0,
    )
    tool_canvas.pack()

    tool_label = tk.Label(
        window,
        text="",
        bg="#F5F0E8",
        fg="#173F35",
        font=("TkDefaultFont", 13, "bold"),
        wraplength=380,
        justify="center",
    )
    tool_label.pack(fill="x", padx=20, pady=(0, 8))

    tk.Button(
        window,
        text="Close",
        command=close_active_tool,
        bg="#D9EDE5",
        fg="#173F35",
    ).pack(pady=(0, 14))

    tool_started_at = root.tk.call("clock", "milliseconds")
    update_reset_tool()


def update_reset_tool():
    global tool_timer

    if tool_window is None or tool_kind != "reset":
        return

    elapsed_ms = root.tk.call("clock", "milliseconds") - tool_started_at
    elapsed_seconds = max(0, int(elapsed_ms / 1000))
    remaining = max(0, 120 - elapsed_seconds)

    if elapsed_seconds < 20:
        cue = "Look at something about 20 feet away."
    elif elapsed_seconds < 50:
        cue = "Drop your shoulders and let your hands rest."
    elif elapsed_seconds < 90:
        cue = "Stand or stay seated, then try a gentle stretch."
    elif remaining > 0:
        cue = "Take a comfortable breath and let your eyes rest."
    else:
        cue = "Reset complete. Welcome back, at your own pace."

    if tool_label is not None:
        tool_label.config(text=f"{cue}\n\n{remaining // 60}:{remaining % 60:02d} remaining")

    if tool_canvas is not None:
        tool_canvas.delete("all")
        center = 90
        tool_canvas.create_oval(
            22,
            22,
            158,
            158,
            outline="#D9EDE5",
            width=12,
        )
        extent = -360 * (remaining / 120)
        tool_canvas.create_arc(
            22,
            22,
            158,
            158,
            start=90,
            extent=extent,
            style="arc",
            outline="#285C4D",
            width=12,
        )
        tool_canvas.create_text(
            center,
            center,
            text=f"{remaining // 60}:{remaining % 60:02d}",
            fill="#173F35",
            font=("TkDefaultFont", 20, "bold"),
        )

    if remaining == 0:
        tool_timer = None
        return

    tool_timer = root.after(250, update_reset_tool)


def open_calm_menu(event):
    menu = tk.Menu(root, tearoff=0)

    menu.add_command(
        label="Box Breathing (4-4-4-4)",
        command=open_box_breathing,
    )
    menu.add_command(
        label="5-4-3-2-1 Sensory Grounding",
        command=open_grounding_tool,
    )
    menu.add_command(
        label="2-Minute Eye & Body Reset",
        command=open_eye_body_reset,
    )

    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()


def start_buddy_press(event):
    root.press_x = event.x_root
    root.press_y = event.y_root
    root.drag_start_x = root.winfo_x()
    root.drag_start_y = root.winfo_y()
    root.dragging = False


def drag_window(event):
    delta_x = event.x_root - root.press_x
    delta_y = event.y_root - root.press_y

    if abs(delta_x) > DRAG_THRESHOLD or abs(delta_y) > DRAG_THRESHOLD:
        root.dragging = True

    if not root.dragging:
        return

    max_x = max(0, root.winfo_screenwidth() - WINDOW_SIZE)
    max_y = max(0, root.winfo_screenheight() - WINDOW_SIZE)

    x = max(0, min(root.drag_start_x + delta_x, max_x))
    y = max(0, min(root.drag_start_y + delta_y, max_y))
    root.geometry(f"+{x}+{y}")


def finish_buddy_press(event):
    if not root.dragging:
        open_box_breathing()
    root.dragging = False


def show_context_menu(event):
    menu = tk.Menu(root, tearoff=0)

    menu.add_command(
        label="Reminders, To-Do & Timer Settings...",
        command=open_manager_from_menu,
    )
    menu.add_command(
        label="Set Current Task...",
        command=ask_for_task,
    )
    menu.add_separator()

    calm_menu = tk.Menu(menu, tearoff=0)
    calm_menu.add_command(
        label="Box Breathing (4-4-4-4)",
        command=open_box_breathing,
    )
    calm_menu.add_command(
        label="5-4-3-2-1 Sensory Grounding",
        command=open_grounding_tool,
    )
    calm_menu.add_command(
        label="2-Minute Eye & Body Reset",
        command=open_eye_body_reset,
    )
    menu.add_cascade(label="Calm & Focus Tools", menu=calm_menu)

    menu.add_checkbutton(
        label="Fast demo mode (every 5 seconds)",
        variable=fast_demo_mode,
        command=toggle_fast_demo,
    )
    menu.add_separator()
    menu.add_command(label="Exit Worky", command=root.destroy)

    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()


canvas = tk.Canvas(
    root,
    width=WINDOW_SIZE,
    height=WINDOW_SIZE,
    bg="#F5F0E8",
    highlightthickness=0,
)
canvas.pack()

# Optional image loading. If buddy.png is absent or invalid, draw the default buddy.
buddy_image = None
try:
    buddy_image = tk.PhotoImage(file="buddy.png")
except tk.TclError:
    buddy_image = None

if buddy_image is not None:
    canvas.create_image(55, 55, image=buddy_image)
else:
    canvas.create_oval(8, 8, 102, 102, fill="#D9EDE5", outline="#285C4D", width=2)
    canvas.create_oval(30, 28, 80, 78, fill="#FFD28A", outline="#704A22", width=2)
    canvas.create_oval(43, 45, 48, 50, fill="#25332E", outline="")
    canvas.create_oval(62, 45, 67, 50, fill="#25332E", outline="")
    canvas.create_arc(
        46,
        48,
        64,
        65,
        start=200,
        extent=140,
        style=tk.ARC,
        outline="#25332E",
        width=2,
    )
    canvas.create_text(
        55,
        84,
        text="Worky",
        fill="#173F35",
        font=("TkDefaultFont", 10, "bold"),
    )

# Bind once to the canvas so a click or drag is handled only once.
canvas.bind("<ButtonPress-1>", start_buddy_press)
canvas.bind("<B1-Motion>", drag_window)
canvas.bind("<ButtonRelease-1>", finish_buddy_press)
canvas.bind("<Button-3>", show_context_menu)

schedule_cycle()
root.mainloop()