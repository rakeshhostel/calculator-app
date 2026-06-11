"""
Professional Calculator — Windows / Android Style
===================================================
A full-featured, dark-themed calculator built with Tkinter.
Mimics the look and behaviour of Windows 11 / Android calculators.

Features:
  • Standard button grid (0-9, +, -, ×, ÷, =)
  • Percentage, square-root, square, reciprocal
  • Sign toggle (+/-)  and  backspace (⌫)
  • Memory operations: MC, MR, M+, M-, MS
  • Expression history panel (toggle with 🕘 button)
  • Full keyboard support
  • Smooth hover animations on every button
  • Premium dark glassmorphism aesthetic

No third-party libraries — runs with standard Python 3.x.
  python calculator.py
"""

import tkinter as tk
from tkinter import font as tkfont
import math

# ─────────────────────────────────────────────
#  COLOUR TOKENS
# ─────────────────────────────────────────────
BG_BASE      = "#1C1C1C"
BG_DISPLAY   = "#1C1C1C"
BG_BTN_NUM   = "#3B3B3B"
BG_BTN_OP    = "#323232"
BG_BTN_TOP   = "#272727"
BG_BTN_EQ    = "#6A5ACD"   # slate-blue / violet accent
BG_HISTORY   = "#252525"
BORDER_CLR   = "#3A3A3A"

TEXT_WHITE   = "#FFFFFF"
TEXT_DISPLAY = "#FFFFFF"
TEXT_EXPR    = "#A0A0A0"
TEXT_MUTED   = "#888888"

HOVER_NUM    = "#4A4A4A"
HOVER_OP     = "#434343"
HOVER_TOP    = "#333333"
HOVER_EQ     = "#7B6EE0"
ACTIVE_NUM   = "#555555"
ACTIVE_EQ    = "#8B7FF0"

SUCCESS_GRN  = "#3ECF8E"
WARN_AMB     = "#F7C96F"
ERR_ROSE     = "#F76F8E"


def _hex_blend(c1: str, c2: str, t: float) -> str:
    """Linear blend two hex colours; t ∈ [0, 1]."""
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


# ─────────────────────────────────────────────
#  HOVER BUTTON (label-based, cross-platform)
# ─────────────────────────────────────────────
class CalcButton(tk.Label):
    """A label styled as a calculator button with hover animation."""

    def __init__(self, parent, text, command,
                 bg=BG_BTN_NUM, fg=TEXT_WHITE,
                 hover_bg=HOVER_NUM, active_bg=ACTIVE_NUM,
                 font_obj=None, width=0, height=0, **kw):
        super().__init__(parent, text=text, bg=bg, fg=fg,
                         cursor="hand2", anchor="center",
                         width=width, height=height, **kw)
        if font_obj:
            self.config(font=font_obj)
        self._bg       = bg
        self._fg       = fg
        self._hbg      = hover_bg
        self._abg      = active_bg
        self._cmd      = command
        self._steps    = 6
        self._after_id = None

        self.bind("<Enter>",          self._enter)
        self.bind("<Leave>",          self._leave)
        self.bind("<ButtonPress-1>",  self._press)
        self.bind("<ButtonRelease-1>", self._release)

    def _anim(self, step, fwd):
        t = step / self._steps
        bg = _hex_blend(self._bg, self._hbg, t if fwd else 1 - t)
        self.config(bg=bg)
        if step < self._steps:
            self._after_id = self.after(10, self._anim, step + 1, fwd)

    def _cancel(self):
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _enter(self, _e=None):
        self._cancel(); self._anim(0, True)

    def _leave(self, _e=None):
        self._cancel(); self._anim(0, False)

    def _press(self, _e=None):
        self.config(bg=self._abg)

    def _release(self, _e=None):
        self.config(bg=self._hbg)
        if self._cmd:
            self._cmd()


# ─────────────────────────────────────────────
#  MAIN CALCULATOR
# ─────────────────────────────────────────────
class Calculator(tk.Tk):
    """Full-featured calculator mimicking Windows / Android style."""

    MAX_DIGITS = 16

    def __init__(self):
        super().__init__()
        self.title("Calculator")
        self.configure(bg=BG_BASE)
        self.resizable(False, False)

        # ── state ─────────────────────────────
        self._current    = "0"       # number on display
        self._expression = ""        # expression string shown above
        self._pending_op = None      # operator waiting to be applied
        self._accumulator = None     # left operand
        self._last_op    = None      # for repeat-equals
        self._last_val   = None      # for repeat-equals
        self._new_number = True      # next digit replaces display
        self._error      = False     # error state
        self._memory     = 0.0       # memory register
        self._history: list[str] = []  # calculation history
        self._history_visible = False

        self._build_fonts()
        self._build_ui()
        self._bind_keyboard()
        self._center(380, 620)

    # ── fonts ─────────────────────────────────
    def _build_fonts(self):
        self.f_expr   = tkfont.Font(family="Segoe UI", size=13)
        self.f_disp   = tkfont.Font(family="Segoe UI", size=38, weight="bold")
        self.f_btn    = tkfont.Font(family="Segoe UI", size=18)
        self.f_btn_sm = tkfont.Font(family="Segoe UI", size=13)
        self.f_mem    = tkfont.Font(family="Segoe UI", size=11)
        self.f_hist   = tkfont.Font(family="Segoe UI", size=12)

    # ── layout ────────────────────────────────
    def _build_ui(self):
        # Container
        self._main = tk.Frame(self, bg=BG_BASE)
        self._main.pack(fill=tk.BOTH, expand=True)

        self._build_display(self._main)
        self._build_memory_row(self._main)
        self._build_buttons(self._main)

        # History panel (hidden by default)
        self._history_panel = tk.Frame(self, bg=BG_HISTORY, width=300)
        self._history_title = tk.Label(self._history_panel, text="History",
                                        font=self.f_btn, bg=BG_HISTORY,
                                        fg=TEXT_WHITE, anchor="w", padx=16, pady=12)
        self._history_title.pack(fill=tk.X)
        tk.Frame(self._history_panel, height=1, bg=BORDER_CLR).pack(fill=tk.X)

        self._history_list = tk.Frame(self._history_panel, bg=BG_HISTORY)
        self._history_list.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)

    # ── display area ──────────────────────────
    def _build_display(self, parent):
        disp = tk.Frame(parent, bg=BG_DISPLAY, padx=20, pady=10)
        disp.pack(fill=tk.X)

        # Top-right: history toggle
        top_row = tk.Frame(disp, bg=BG_DISPLAY)
        top_row.pack(fill=tk.X)

        self._lbl_mem_ind = tk.Label(top_row, text="", font=self.f_mem,
                                      bg=BG_DISPLAY, fg=TEXT_MUTED, anchor="w")
        self._lbl_mem_ind.pack(side=tk.LEFT)

        hist_btn = tk.Label(top_row, text="🕘", font=self.f_btn_sm,
                            bg=BG_DISPLAY, fg=TEXT_MUTED, cursor="hand2", padx=4)
        hist_btn.pack(side=tk.RIGHT)
        hist_btn.bind("<ButtonRelease-1>", lambda _: self._toggle_history())

        # Expression line
        self._lbl_expr = tk.Label(disp, text="", font=self.f_expr,
                                   bg=BG_DISPLAY, fg=TEXT_EXPR, anchor="e")
        self._lbl_expr.pack(fill=tk.X, pady=(4, 0))

        # Main display number
        self._lbl_display = tk.Label(disp, text="0", font=self.f_disp,
                                      bg=BG_DISPLAY, fg=TEXT_DISPLAY, anchor="e")
        self._lbl_display.pack(fill=tk.X, pady=(0, 4))

    # ── memory row ────────────────────────────
    def _build_memory_row(self, parent):
        row = tk.Frame(parent, bg=BG_BASE, padx=4, pady=2)
        row.pack(fill=tk.X)
        mem_btns = [
            ("MC", self._mem_clear),
            ("MR", self._mem_recall),
            ("M+", self._mem_add),
            ("M−", self._mem_sub),
            ("MS", self._mem_store),
        ]
        for i, (txt, cmd) in enumerate(mem_btns):
            row.columnconfigure(i, weight=1)
            b = CalcButton(row, text=txt, command=cmd,
                           bg=BG_BASE, fg=TEXT_MUTED,
                           hover_bg=BG_BTN_TOP, active_bg=HOVER_TOP,
                           font_obj=self.f_mem)
            b.grid(row=0, column=i, sticky="ew", padx=1, pady=1, ipady=4)

    # ── button grid ───────────────────────────
    def _build_buttons(self, parent):
        grid = tk.Frame(parent, bg=BG_BASE, padx=4, pady=4)
        grid.pack(fill=tk.BOTH, expand=True)

        # Layout: rows of (text, handler, bg, hover_bg, active_bg, colspan)
        rows = [
            [("%",   lambda: self._unary_op("pct"),   BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1),
             ("CE",  self._clear_entry,               BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1),
             ("C",   self._clear_all,                 BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1),
             ("⌫",  self._backspace,                  BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1)],

            [("¹⁄ₓ", lambda: self._unary_op("inv"),  BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1),
             ("x²",  lambda: self._unary_op("sqr"),   BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1),
             ("√x",  lambda: self._unary_op("sqrt"),  BG_BTN_TOP, HOVER_TOP, HOVER_TOP, 1),
             ("÷",   lambda: self._op_pressed("÷"),   BG_BTN_OP,  HOVER_OP,  HOVER_OP,  1)],

            [("7", lambda: self._digit("7"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("8", lambda: self._digit("8"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("9", lambda: self._digit("9"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("×", lambda: self._op_pressed("×"), BG_BTN_OP, HOVER_OP, HOVER_OP, 1)],

            [("4", lambda: self._digit("4"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("5", lambda: self._digit("5"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("6", lambda: self._digit("6"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("−", lambda: self._op_pressed("−"), BG_BTN_OP, HOVER_OP, HOVER_OP, 1)],

            [("1", lambda: self._digit("1"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("2", lambda: self._digit("2"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("3", lambda: self._digit("3"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("+", lambda: self._op_pressed("+"), BG_BTN_OP, HOVER_OP, HOVER_OP, 1)],

            [("±",  self._negate,            BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("0",  lambda: self._digit("0"), BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             (".",  self._decimal,            BG_BTN_NUM, HOVER_NUM, ACTIVE_NUM, 1),
             ("=",  self._equals,             BG_BTN_EQ,  HOVER_EQ,  ACTIVE_EQ,  1)],
        ]

        for r, row_data in enumerate(rows):
            grid.rowconfigure(r, weight=1)
            col = 0
            for (txt, cmd, bg, hbg, abg, span) in row_data:
                grid.columnconfigure(col, weight=1)
                is_num = txt.isdigit() or txt in (".", "±")
                f = self.f_btn if is_num or txt == "=" else self.f_btn_sm
                fg = TEXT_WHITE
                b = CalcButton(grid, text=txt, command=cmd,
                               bg=bg, fg=fg, hover_bg=hbg, active_bg=abg,
                               font_obj=f)
                b.grid(row=r, column=col, columnspan=span,
                       sticky="nsew", padx=2, pady=2, ipady=6)
                col += span

    # ── keyboard bindings ─────────────────────
    def _bind_keyboard(self):
        self.bind("<Key>", self._on_key)

    def _on_key(self, event):
        k = event.char
        ks = event.keysym

        if k in "0123456789":
            self._digit(k)
        elif k == ".":
            self._decimal()
        elif k == "+" :
            self._op_pressed("+")
        elif k == "-":
            self._op_pressed("−")
        elif k == "*":
            self._op_pressed("×")
        elif k == "/":
            self._op_pressed("÷")
        elif k == "%" :
            self._unary_op("pct")
        elif k in ("=", "\r"):
            self._equals()
        elif ks == "BackSpace":
            self._backspace()
        elif ks == "Escape":
            self._clear_all()
        elif ks == "Delete":
            self._clear_entry()

    # ─────────────────────────────────────────
    #  DISPLAY HELPERS
    # ─────────────────────────────────────────

    def _update_display(self):
        """Refresh both the main number and expression labels."""
        txt = self._current
        # Auto-shrink font for long numbers
        length = len(txt.replace("-", "").replace(".", ""))
        if length > 12:
            self._lbl_display.config(font=tkfont.Font(family="Segoe UI", size=22, weight="bold"))
        elif length > 9:
            self._lbl_display.config(font=tkfont.Font(family="Segoe UI", size=28, weight="bold"))
        else:
            self._lbl_display.config(font=self.f_disp)

        self._lbl_display.config(text=txt, fg=TEXT_DISPLAY)
        self._lbl_expr.config(text=self._expression)
        # Memory indicator
        self._lbl_mem_ind.config(text="M" if self._memory != 0 else "")

    def _set_display(self, value: str):
        self._current = value
        self._update_display()

    def _set_error(self, msg: str):
        self._error = True
        self._current = msg
        self._lbl_display.config(text=msg, fg=ERR_ROSE)

    def _format_number(self, n: float) -> str:
        """Format a float for display: no trailing .0, up to 15 sig-figs."""
        if math.isnan(n):
            return "Invalid input"
        if math.isinf(n):
            return "Overflow"
        if n == int(n) and abs(n) < 1e15:
            s = str(int(n))
        else:
            s = f"{n:.15g}"
        # Add thousands separators for the integer part
        if "." in s:
            int_part, dec_part = s.split(".", 1)
        else:
            int_part, dec_part = s, None
        neg = int_part.startswith("-")
        digits = int_part.lstrip("-")
        # Insert commas
        result = ""
        for i, ch in enumerate(reversed(digits)):
            if i > 0 and i % 3 == 0:
                result = "," + result
            result = ch + result
        if neg:
            result = "-" + result
        if dec_part is not None:
            result += "." + dec_part
        return result

    def _parse_display(self) -> float:
        """Parse the current display string back to float."""
        return float(self._current.replace(",", ""))

    # ─────────────────────────────────────────
    #  INPUT ACTIONS
    # ─────────────────────────────────────────

    def _digit(self, d: str):
        if self._error:
            self._clear_all()
        if self._new_number:
            self._current = d
            self._new_number = False
        else:
            raw = self._current.replace(",", "")
            if len(raw.replace("-", "").replace(".", "")) >= self.MAX_DIGITS:
                return  # max digits reached
            self._current = raw + d
        # Re-format with commas for integer part while typing
        self._current = self._format_typing(self._current)
        self._update_display()

    def _format_typing(self, s: str) -> str:
        """Add commas to the integer part while user is typing."""
        neg = s.startswith("-")
        s_clean = s.lstrip("-")
        if "." in s_clean:
            int_part, dec_part = s_clean.split(".", 1)
        else:
            int_part, dec_part = s_clean, None

        # Remove existing commas
        int_part = int_part.replace(",", "")
        # Add commas
        result = ""
        for i, ch in enumerate(reversed(int_part)):
            if i > 0 and i % 3 == 0:
                result = "," + result
            result = ch + result

        if dec_part is not None:
            result += "." + dec_part
        if neg:
            result = "-" + result
        return result

    def _decimal(self):
        if self._error:
            self._clear_all()
        if self._new_number:
            self._current = "0."
            self._new_number = False
        elif "." not in self._current:
            self._current = self._current + "."
        self._update_display()

    def _negate(self):
        if self._error or self._current in ("0", "0."):
            return
        raw = self._current.replace(",", "")
        if raw.startswith("-"):
            raw = raw[1:]
        else:
            raw = "-" + raw
        self._current = self._format_typing(raw)
        self._update_display()

    def _backspace(self):
        if self._error or self._new_number:
            return
        raw = self._current.replace(",", "")
        if len(raw) <= 1 or (len(raw) == 2 and raw.startswith("-")):
            self._current = "0"
            self._new_number = True
        else:
            raw = raw[:-1]
            self._current = self._format_typing(raw)
        self._update_display()

    # ── clear ─────────────────────────────────
    def _clear_entry(self):
        """CE — clear the current entry only."""
        self._current = "0"
        self._new_number = True
        self._error = False
        self._update_display()

    def _clear_all(self):
        """C — full reset."""
        self._current = "0"
        self._expression = ""
        self._pending_op = None
        self._accumulator = None
        self._last_op = None
        self._last_val = None
        self._new_number = True
        self._error = False
        self._update_display()

    # ─────────────────────────────────────────
    #  OPERATIONS
    # ─────────────────────────────────────────

    def _compute(self, a: float, op: str, b: float) -> float | None:
        """Perform a binary operation. Returns None on error."""
        try:
            if op == "+":
                return a + b
            elif op == "−":
                return a - b
            elif op == "×":
                return a * b
            elif op == "÷":
                if b == 0:
                    return None  # division by zero
                return a / b
        except Exception:
            return None

    def _op_pressed(self, op: str):
        """User pressed an operator (+, −, ×, ÷)."""
        if self._error:
            return

        current_val = self._parse_display()

        if self._pending_op and not self._new_number:
            # Chain: evaluate the pending operation first
            result = self._compute(self._accumulator, self._pending_op, current_val)
            if result is None:
                self._set_error("Cannot divide by zero")
                self._expression = ""
                return
            self._accumulator = result
            self._set_display(self._format_number(result))
            self._expression = f"{self._format_number(result)} {op}"
        else:
            if self._accumulator is None or self._new_number:
                self._accumulator = current_val
            self._expression = f"{self._format_number(current_val)} {op}"

        self._pending_op = op
        self._new_number = True
        self._last_op = None  # reset repeat-equals
        self._last_val = None
        self._update_display()

    def _equals(self):
        """User pressed =."""
        if self._error:
            return

        current_val = self._parse_display()

        if self._pending_op:
            # Normal: accumulator OP current
            a = self._accumulator
            b = current_val
            op = self._pending_op

            result = self._compute(a, op, b)
            if result is None:
                expr = f"{self._format_number(a)} {op} {self._format_number(b)} ="
                self._expression = expr
                self._set_error("Cannot divide by zero")
                self._pending_op = None
                self._accumulator = None
                return

            expr = f"{self._format_number(a)} {op} {self._format_number(b)} ="
            self._expression = expr
            self._history.append(f"{expr} {self._format_number(result)}")
            self._set_display(self._format_number(result))
            self._accumulator = result

            # Store for repeat-equals
            self._last_op = op
            self._last_val = b
            self._pending_op = None
            self._new_number = True

        elif self._last_op:
            # Repeat last operation (pressing = again)
            a = current_val
            b = self._last_val
            op = self._last_op

            result = self._compute(a, op, b)
            if result is None:
                self._set_error("Cannot divide by zero")
                return

            expr = f"{self._format_number(a)} {op} {self._format_number(b)} ="
            self._expression = expr
            self._history.append(f"{expr} {self._format_number(result)}")
            self._set_display(self._format_number(result))
            self._accumulator = result
            self._new_number = True

        self._update_display()

    # ── unary operations ──────────────────────
    def _unary_op(self, kind: str):
        if self._error:
            return
        val = self._parse_display()
        display_val = self._current

        try:
            if kind == "pct":
                if self._accumulator is not None and self._pending_op:
                    result = self._accumulator * val / 100
                else:
                    result = val / 100
                expr_part = f"{self._format_number(result)}"
            elif kind == "inv":
                if val == 0:
                    self._set_error("Cannot divide by zero")
                    return
                result = 1 / val
                expr_part = f"1/({display_val})"
            elif kind == "sqr":
                result = val ** 2
                expr_part = f"sqr({display_val})"
            elif kind == "sqrt":
                if val < 0:
                    self._set_error("Invalid input")
                    return
                result = math.sqrt(val)
                expr_part = f"√({display_val})"
            else:
                return

            self._set_display(self._format_number(result))

            # Update expression with the unary wrapper
            if self._pending_op:
                self._expression = f"{self._format_number(self._accumulator)} {self._pending_op} {expr_part}"
            else:
                self._expression = expr_part

            self._new_number = True
            self._update_display()

        except (ValueError, OverflowError):
            self._set_error("Overflow")

    # ─────────────────────────────────────────
    #  MEMORY
    # ─────────────────────────────────────────

    def _mem_clear(self):
        self._memory = 0.0
        self._update_display()

    def _mem_recall(self):
        if self._memory != 0:
            self._current = self._format_number(self._memory)
            self._new_number = True
            self._update_display()

    def _mem_add(self):
        if not self._error:
            self._memory += self._parse_display()
            self._new_number = True
            self._update_display()

    def _mem_sub(self):
        if not self._error:
            self._memory -= self._parse_display()
            self._new_number = True
            self._update_display()

    def _mem_store(self):
        if not self._error:
            self._memory = self._parse_display()
            self._new_number = True
            self._update_display()

    # ─────────────────────────────────────────
    #  HISTORY PANEL
    # ─────────────────────────────────────────

    def _toggle_history(self):
        if self._history_visible:
            self._history_panel.place_forget()
            self._history_visible = False
        else:
            self._refresh_history()
            self._history_panel.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._history_panel.lift()
            self._history_visible = True

    def _refresh_history(self):
        for w in self._history_list.winfo_children():
            w.destroy()

        if not self._history:
            tk.Label(self._history_list, text="There's no history yet",
                     font=self.f_mem, bg=BG_HISTORY, fg=TEXT_MUTED).pack(
                         pady=40, anchor="center")
        else:
            # Show most recent first
            for entry in reversed(self._history[-20:]):
                f = tk.Frame(self._history_list, bg=BG_HISTORY, cursor="hand2")
                f.pack(fill=tk.X, pady=4)
                parts = entry.rsplit("= ", 1)
                if len(parts) == 2:
                    tk.Label(f, text=parts[0] + "=", font=self.f_mem,
                             bg=BG_HISTORY, fg=TEXT_MUTED, anchor="e").pack(fill=tk.X)
                    tk.Label(f, text=parts[1], font=self.f_hist,
                             bg=BG_HISTORY, fg=TEXT_WHITE, anchor="e").pack(fill=tk.X)
                else:
                    tk.Label(f, text=entry, font=self.f_mem,
                             bg=BG_HISTORY, fg=TEXT_WHITE, anchor="e").pack(fill=tk.X)

        # Close button at bottom
        close = CalcButton(self._history_list, text="Close History",
                           command=self._toggle_history,
                           bg=BG_BTN_TOP, fg=TEXT_WHITE,
                           hover_bg=HOVER_TOP, active_bg=HOVER_TOP,
                           font_obj=self.f_btn_sm)
        close.pack(fill=tk.X, pady=(16, 0), ipady=8)

    # ── window centering ──────────────────────
    def _center(self, w: int, h: int):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = Calculator()
    app.mainloop()
