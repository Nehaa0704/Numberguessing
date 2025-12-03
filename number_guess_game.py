#!/usr/bin/env python3
"""
Improved Number Guessing Game (Tkinter GUI)
Features:
- Light/Dark theme toggle
- Font size slider (accessibility)
- Best score persistence (best_score.json)
- Confetti animation on win
- Clear history, percent progress, improved layout & styles
- Keyboard shortcuts: Enter = Guess, Ctrl+N = New Game, Ctrl+C = Clear history
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
import json
import os
import time
import threading

# -------------------- Config --------------------
DEFAULT_MIN = 1
DEFAULT_MAX = 100
BEST_SCORE_FILE = "best_score.json"

# -------------------- Utilities --------------------
def load_best_score():
    if not os.path.exists(BEST_SCORE_FILE):
        return None
    try:
        with open(BEST_SCORE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("best_attempts")
    except Exception:
        return None

def save_best_score(attempts):
    try:
        with open(BEST_SCORE_FILE, "w", encoding="utf-8") as f:
            json.dump({"best_attempts": attempts}, f)
    except Exception:
        pass

# -------------------- Main App --------------------
class NumberGuessingGame(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Number Guessing Game — Improved UI")
        self.geometry("760x480")
        self.minsize(640, 420)
        self.configure(bg="#f2f4f8")

        # State vars
        self.min_val = tk.IntVar(value=DEFAULT_MIN)
        self.max_val = tk.IntVar(value=DEFAULT_MAX)
        self.difficulty = tk.StringVar(value="Medium")
        self.max_attempts = tk.IntVar(value=10)
        self.attempts_left = tk.IntVar(value=0)
        self.attempts_used = tk.IntVar(value=0)
        self.goal = None
        self.history = []
        self.best_score = load_best_score()
        self.theme = tk.StringVar(value="Light")
        self.font_size = tk.IntVar(value=11)

        # Styles
        self.style = ttk.Style(self)
        # Setup initial theme
        self._setup_styles()
        self._build_ui()
        self.start_new_game()

        # Bind shortcuts
        self.bind("<Return>", lambda e: self.check_guess())
        self.bind_all("<Control-n>", lambda e: self.start_new_game())
        self.bind_all("<Control-N>", lambda e: self.start_new_game())
        self.bind_all("<Control-c>", lambda e: self.clear_history())
        self.bind_all("<Control-C>", lambda e: self.clear_history())

    # -------------------- Styles & Theme --------------------
    def _setup_styles(self):
        # Basic style settings; updated on theme change
        base = {
            "Light": {
                "bg": "#f2f4f8",
                "card": "#ffffff",
                "fg": "#0b2545",
                "muted": "#5b6b82",
                "accent": "#3b82f6",
                "btn_bg": "#3b82f6",
                "btn_fg": "#ffffff",
            },
            "Dark": {
                "bg": "#0f1724",
                "card": "#0b1220",
                "fg": "#e6eef8",
                "muted": "#9aa9c7",
                "accent": "#60a5fa",
                "btn_bg": "#2563eb",
                "btn_fg": "#ffffff",
            },
        }
        self._palette = base

        # apply styles to ttk
        self._apply_theme()

    def _apply_theme(self):
        th = self.theme.get()
        pal = self._palette.get(th, self._palette["Light"])
        self.configure(bg=pal["bg"])
        self.style.configure("Card.TFrame", background=pal["card"])
        self.style.configure("TFrame", background=pal["bg"])
        self.style.configure("TLabel", background=pal["card"], foreground=pal["fg"], font=("Segoe UI", self.font_size.get()))
        self.style.configure("Header.TLabel", background=pal["bg"], foreground=pal["fg"], font=("Segoe UI", self.font_size.get()+6, "bold"))
        self.style.configure("Muted.TLabel", background=pal["bg"], foreground=pal["muted"], font=("Segoe UI", max(self.font_size.get()-1, 9)))
        self.style.configure("Accent.TLabel", background=pal["card"], foreground=pal["accent"], font=("Segoe UI", self.font_size.get()))
        self.style.configure("Primary.TButton", background=pal["btn_bg"], foreground=pal["btn_fg"], font=("Segoe UI", self.font_size.get()))
        self.style.map("Primary.TButton",
                       background=[("active", pal["accent"])],
                       foreground=[("disabled", pal["btn_fg"])])
        self.style.configure("Secondary.TButton", background=pal["card"], foreground=pal["fg"], font=("Segoe UI", self.font_size.get()))
        self.style.configure("TEntry", font=("Segoe UI", self.font_size.get()))
        # Configure Text widget default background/fg via widget-level config later
        # Update any UI elements that need color refresh
        if hasattr(self, "main_card"):
            self._refresh_widget_colors()

    # -------------------- UI Build --------------------
    def _build_ui(self):
        # Top header
        header = ttk.Label(self, text="Number Guessing Game", style="Header.TLabel")
        header.pack(pady=(12,6))

        # Main container
        container = ttk.Frame(self, style="TFrame")
        container.pack(fill="both", expand=True, padx=16, pady=8)

        # Left controls (card)
        left = ttk.Frame(container, style="Card.TFrame")
        left.place(relx=0.02, rely=0.04, relwidth=0.36, relheight=0.92)  # using place for aesthetic layout
        self.main_card = left

        # Right play area
        right = ttk.Frame(container, style="Card.TFrame")
        right.place(relx=0.40, rely=0.04, relwidth=0.58, relheight=0.92)
        self.play_card = right

        # LEFT - controls content
        ttk.Label(left, text="Game Settings", style="TLabel").pack(anchor="w", padx=14, pady=(12,4))
        ttk.Label(left, text="Choose range and difficulty", style="Muted.TLabel").pack(anchor="w", padx=14)

        settings = ttk.Frame(left, style="Card.TFrame")
        settings.pack(fill="x", padx=12, pady=10)

        lbl_min = ttk.Label(settings, text="Min:")
        lbl_min.grid(row=0, column=0, sticky="w")
        self.min_entry = ttk.Entry(settings, textvariable=self.min_val, width=8)
        self.min_entry.grid(row=0, column=1, padx=(6,12), pady=6, sticky="w")

        lbl_max = ttk.Label(settings, text="Max:")
        lbl_max.grid(row=1, column=0, sticky="w")
        self.max_entry = ttk.Entry(settings, textvariable=self.max_val, width=8)
        self.max_entry.grid(row=1, column=1, padx=(6,12), pady=6, sticky="w")

        ttk.Label(settings, text="Difficulty:").grid(row=2, column=0, sticky="w")
        diff = ttk.Combobox(settings, textvariable=self.difficulty, values=["Easy","Medium","Hard","Custom"], state="readonly", width=12)
        diff.grid(row=2, column=1, sticky="w", padx=(6,12))
        diff.bind("<<ComboboxSelected>>", lambda e: self._apply_difficulty())

        # Attempt UI
        attempt_frame = ttk.Frame(left, style="Card.TFrame")
        attempt_frame.pack(fill="x", padx=12, pady=(0,8))
        self.attempts_label = ttk.Label(attempt_frame, text="Attempts left: —", style="TLabel")
        self.attempts_label.pack(side="left", anchor="w")
        ttk.Button(attempt_frame, text="New Game", command=self.start_new_game, style="Primary.TButton").pack(side="right")

        # Accessibility & theme options
        ttk.Separator(left, orient="horizontal").pack(fill="x", padx=12, pady=8)
        ttk.Label(left, text="Appearance", style="TLabel").pack(anchor="w", padx=14)
        theme_frame = ttk.Frame(left, style="Card.TFrame")
        theme_frame.pack(fill="x", padx=12, pady=(6,8))
        ttk.Radiobutton(theme_frame, text="Light", variable=self.theme, value="Light", command=self._on_theme_changed).grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(theme_frame, text="Dark", variable=self.theme, value="Dark", command=self._on_theme_changed).grid(row=0, column=1, sticky="w")

        ttk.Label(left, text="Font size:", style="Muted.TLabel").pack(anchor="w", padx=14, pady=(6,0))
        font_slider = ttk.Scale(left, from_=9, to=18, variable=self.font_size, command=lambda e: self._on_font_size_changed())
        font_slider.pack(fill="x", padx=12, pady=(2,8))

        # History and controls
        ttk.Separator(left, orient="horizontal").pack(fill="x", padx=12, pady=8)
        ttk.Label(left, text="History", style="TLabel").pack(anchor="w", padx=14)
        hist_frame = ttk.Frame(left, style="Card.TFrame")
        hist_frame.pack(fill="both", expand=True, padx=12, pady=(6,12))

        self.history_text = tk.Text(hist_frame, height=8, wrap="word", state="disabled", bd=0, padx=6, pady=6, relief="flat", font=("Segoe UI", self.font_size.get()))
        self.history_text.pack(fill="both", expand=True)
        # Buttons under history
        hbtn_frame = ttk.Frame(left, style="Card.TFrame")
        hbtn_frame.pack(fill="x", padx=12, pady=(0,12))
        ttk.Button(hbtn_frame, text="Clear History (Ctrl+C)", command=self.clear_history, style="Secondary.TButton").pack(side="left")
        ttk.Button(hbtn_frame, text="Show Best Score", command=self.show_best_score, style="Secondary.TButton").pack(side="right")

        # RIGHT - play area
        ttk.Label(right, text="Play", style="TLabel").pack(anchor="w", padx=14, pady=(12,4))
        ttk.Label(right, text="Enter a guess and get hints. Press Enter to submit.", style="Muted.TLabel").pack(anchor="w", padx=14)

        play_area = ttk.Frame(right, style="Card.TFrame")
        play_area.pack(fill="both", expand=True, padx=12, pady=12)

        # Guess input row
        guess_row = ttk.Frame(play_area, style="Card.TFrame")
        guess_row.pack(fill="x", pady=(6,8))
        ttk.Label(guess_row, text="Your guess:", style="TLabel").pack(side="left")
        self.guess_var = tk.StringVar()
        self.guess_entry = ttk.Entry(guess_row, textvariable=self.guess_var, font=("Segoe UI", self.font_size.get()+2))
        self.guess_entry.pack(side="left", padx=(8,10), fill="x", expand=True)
        self.guess_entry.bind("<Return>", lambda e: self.check_guess())
        ttk.Button(guess_row, text="Guess", command=self.check_guess, style="Primary.TButton").pack(side="right")

        # Hint label
        self.hint_label = ttk.Label(play_area, text="Hint: —", style="Accent.TLabel")
        self.hint_label.pack(anchor="w", pady=(8,6), padx=6)

        # Progressbar (percent)
        percent_frame = ttk.Frame(play_area, style="Card.TFrame")
        percent_frame.pack(fill="x", pady=(6,6), padx=6)
        self.progress = ttk.Progressbar(percent_frame, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", expand=True)
        self.progress_label = ttk.Label(percent_frame, text="Closeness: 0%", style="Muted.TLabel")
        self.progress_label.pack(anchor="e", pady=(4,0))

        # Canvas for confetti & visuals
        self.canvas = tk.Canvas(play_area, height=160, bd=0, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=(6,0))

        # Footer - best score display
        footer = ttk.Frame(play_area, style="Card.TFrame")
        footer.pack(fill="x", padx=6, pady=(8,6))
        self.best_label = ttk.Label(footer, text=f"Best Score: {self.best_score if self.best_score else '—'} attempts", style="Muted.TLabel")
        self.best_label.pack(side="left")

        # Initialize widget colors based on theme
        self._refresh_widget_colors()

    def _refresh_widget_colors(self):
        pal = self._palette[self.theme.get()]
        # card BG
        for w in (self.main_card, self.play_card):
            w.configure(style="Card.TFrame")
        # Set Text widget colors manually
        self.history_text.configure(bg=pal["card"], fg=pal["fg"], insertbackground=pal["fg"])
        # Canvas background
        self.canvas.configure(bg=pal["card"], highlightthickness=0)
        # Entry backgrounds (ttk entries on some platforms need style)
        try:
            self.min_entry.configure(background=pal["card"])
            self.max_entry.configure(background=pal["card"])
            self.guess_entry.configure(background=pal["card"])
        except Exception:
            pass
        # Update best label
        self.best_label.configure(text=f"Best Score: {self.best_score if self.best_score else '—'} attempts")

    # -------------------- Interaction handlers --------------------
    def _on_theme_changed(self):
        self._apply_theme()

    def _on_font_size_changed(self):
        self._apply_theme()
        # update dynamic widget fonts
        self.history_text.configure(font=("Segoe UI", self.font_size.get()))
        self.guess_entry.configure(font=("Segoe UI", self.font_size.get()+2))
        self.style.configure("TLabel", font=("Segoe UI", self.font_size.get()))
        self.style.configure("Header.TLabel", font=("Segoe UI", self.font_size.get()+6, "bold"))

    def _apply_difficulty(self):
        d = self.difficulty.get()
        if d == "Easy":
            self.max_val.set(50)
            self.max_attempts.set(14)
        elif d == "Medium":
            self.max_val.set(100)
            self.max_attempts.set(10)
        elif d == "Hard":
            self.max_val.set(500)
            self.max_attempts.set(7)
        else:
            val = simpledialog.askinteger("Custom attempts", "Enter max attempts (1-100):", minvalue=1, maxvalue=100)
            if val:
                self.max_attempts.set(val)
        self._update_attempts_label()

    def _update_attempts_label(self):
        self.attempts_label.configure(text=f"Attempts left: {self.attempts_left.get()}  |  Used: {self.attempts_used.get()}  |  Range: {self.min_val.get()}–{self.max_val.get()}")

    # -------------------- Game lifecycle --------------------
    def start_new_game(self):
        # Validate inputs
        try:
            mn = int(self.min_entry.get())
            mx = int(self.max_entry.get())
            if mn >= mx:
                raise ValueError("min must be < max")
        except Exception:
            messagebox.showerror("Invalid Range", "Please enter a valid integer range (min < max). Resetting to defaults.")
            self.min_val.set(DEFAULT_MIN)
            self.max_val.set(DEFAULT_MAX)
            mn, mx = DEFAULT_MIN, DEFAULT_MAX

        self.goal = random.randint(mn, mx)
        self.history.clear()
        self.attempts_used.set(0)
        self.attempts_left.set(self.max_attempts.get())
        self.guess_var.set("")
        self.hint_label.configure(text=f"Guess a number between {mn} and {mx}")
        self._update_attempts_label()
        self._update_history_display(clear=True)
        self._update_progress(0)
        self.canvas.delete("all")
        self.guess_entry.configure(state="normal")
        self.guess_entry.focus()

    def check_guess(self):
        val = self.guess_var.get().strip()
        if not val:
            return
        try:
            guess = int(val)
        except ValueError:
            messagebox.showwarning("Invalid input", "Please enter a whole number.")
            return

        mn, mx = self.min_val.get(), self.max_val.get()
        if not (mn <= guess <= mx):
            messagebox.showwarning("Out of range", f"Guess must be between {mn} and {mx}.")
            return

        # Update attempts
        self.attempts_used.set(self.attempts_used.get() + 1)
        self.attempts_left.set(self.max_attempts.get() - self.attempts_used.get())
        self.history.append(guess)
        self._update_history_display()

        # Win check
        if guess == self.goal:
            self.hint_label.configure(text=f"🎉 Correct! It was {self.goal}.")
            self._update_progress(100)
            attempts = self.attempts_used.get()
            # Update best score
            if (self.best_score is None) or (attempts < self.best_score):
                self.best_score = attempts
                save_best_score(attempts)
                self.best_label.configure(text=f"Best Score: {self.best_score} attempts")
            # Confetti effect (run in thread so UI not blocked)
            threading.Thread(target=self._confetti_animation, daemon=True).start()
            messagebox.showinfo("You win!", f"Congratulations — you guessed the number in {attempts} attempts!")
            self._end_game()
            return

        # Hint
        direction = "higher ↑" if guess < self.goal else "lower ↓"
        self.hint_label.configure(text=f"Try {direction}")

        # Update percent closeness
        self._update_closeness(guess, mn, mx)

        # Check attempts exhausted
        if self.attempts_left.get() <= 0:
            self.hint_label.configure(text=f"💥 Out of attempts. It was {self.goal}.")
            self._update_progress(100)
            messagebox.showinfo("Game over", f"You ran out of attempts. The number was {self.goal}.")
            self._end_game()
            return

        self._update_attempts_label()
        self.guess_var.set("")
        self.guess_entry.focus()

    def _update_closeness(self, guess, mn, mx):
        distance = abs(self.goal - guess)
        max_distance = max(abs(self.goal - mn), abs(self.goal - mx), 1)
        percent = int((1 - (distance / max_distance)) * 100)
        self._update_progress(percent)

    def _update_progress(self, percent):
        percent = max(0, min(100, percent))
        self.progress["maximum"] = 100
        self.progress["value"] = percent
        self.progress_label.configure(text=f"Closeness: {percent}%")

    def _update_history_display(self, clear=False):
        self.history_text.configure(state="normal")
        if clear:
            self.history_text.delete("1.0", tk.END)
        self.history_text.delete("1.0", tk.END)
        if not self.history:
            self.history_text.insert(tk.END, "No guesses yet.\n")
        else:
            # show with most recent at bottom and index
            for i, g in enumerate(self.history[-50:], start=1):
                self.history_text.insert(tk.END, f"{i}. {g}\n")
        self.history_text.configure(state="disabled")

    def clear_history(self):
        if messagebox.askyesno("Clear history", "Clear all past guesses from the history?"):
            self.history.clear()
            self._update_history_display(clear=True)

    def show_best_score(self):
        if self.best_score:
            messagebox.showinfo("Best Score", f"Best Score: {self.best_score} attempts")
        else:
            messagebox.showinfo("Best Score", "No best score recorded yet. Win a game to set a best score!")

    def _end_game(self):
        self.guess_entry.configure(state="disabled")
        # offer quick restart
        if messagebox.askyesno("Play again?", "Would you like to start a new game?"):
            self.start_new_game()

    # -------------------- Visuals: Confetti --------------------
    def _confetti_animation(self):
        # Simple confetti: spawn colored circles that fall and fade
        colors = ["#ef4444", "#f97316", "#f59e0b", "#10b981", "#06b6d4", "#3b82f6", "#8b5cf6"]
        width = self.canvas.winfo_width() or 400
        height = self.canvas.winfo_height() or 160
        items = []
        for i in range(40):
            x = random.randint(10, max(10, width-10))
            y = random.randint(-40, 0)
            r = random.randint(4, 8)
            col = random.choice(colors)
            item = self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=col, outline="")
            vx = random.uniform(-1.5, 1.5)
            vy = random.uniform(2, 5)
            items.append((item, vx, vy))
        # animate for ~2 seconds
        start = time.time()
        while time.time() - start < 2.2:
            for idx, (item, vx, vy) in enumerate(items):
                try:
                    self.canvas.move(item, vx, vy)
                    coords = self.canvas.coords(item)
                    # rotate slightly by adjusting x velocity
                    if coords and coords[1] > height + 10:
                        # reset to top to keep confetti moving
                        self.canvas.move(item, 0, -(height + random.randint(20, 80)))
                except Exception:
                    pass
            time.sleep(0.02)
        # remove confetti
        try:
            for item, _, _ in items:
                self.canvas.delete(item)
        except Exception:
            pass

# -------------------- Run App --------------------
if __name__ == "__main__":
    app = NumberGuessingGame()
    app.mainloop()
