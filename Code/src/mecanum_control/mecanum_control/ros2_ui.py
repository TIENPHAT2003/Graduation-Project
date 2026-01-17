import os
import signal
import subprocess
import tkinter as tk
from tkinter import messagebox
import sys

# ---------- CẤU HÌNH MÀU SẮC & FONT (Tương thích Linux/Orange Pi) ----------
COLORS = {
    "bg": "#F3F4F6",          # Nền tổng thể xám nhẹ
    "card_bg": "#FFFFFF",     # Nền card trắng
    "primary": "#2563EB",     # Xanh dương đậm
    "text_main": "#111827",   # Chữ đen đậm
    "text_sub": "#4B5563",    # Chữ xám ghi
    "accent_line": "#1E40AF", # Đường kẻ trang trí
    "success": "#10B981",     # Màu nút Run (Xanh lá)
    "danger": "#EF4444",      # Màu nút Stop (Đỏ)
    "disabled": "#9CA3AF",    # Màu vô hiệu hóa
    "shadow": "#D1D5DB"       # Màu bóng đổ
}

# Sử dụng font có sẵn trên hầu hết Linux (DejaVu hoặc sans-serif mặc định)
FONTS = {
    "h1": ("DejaVu Sans", 18, "bold"),
    "h2": ("DejaVu Sans", 14, "bold"),
    "h3": ("DejaVu Sans", 12, "bold"),
    "body": ("DejaVu Sans", 11),
    "mono": ("Liberation Mono", 10),       # Cho log hoặc thông số
    "serif": ("Liberation Serif", 14),     # Giả lập Times New Roman
    "serif_b": ("Liberation Serif", 14, "bold")
}

# ---------- Rounded UI Helpers ----------
def rounded_rect(canvas, x1, y1, x2, y2, r=18, **kwargs):
    points = [
        x1+r, y1,  x2-r, y1,  x2, y1,  x2, y1+r,
        x2, y2-r,  x2, y2,    x2-r, y2, x1+r, y2,
        x1, y2,    x1, y2-r,  x1, y1+r, x1, y1
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)

class RoundedButton(tk.Canvas):
    def __init__(self, master, text="Button", bg=COLORS["success"], hover_bg=None,
                 fg="white", radius=15, width=180, height=60,
                 icon_text=None, command=None):
        super().__init__(master, width=width, height=height, highlightthickness=0, bd=0, bg=master["bg"])

        self._cw = width
        self._ch = height
        self._r = radius
        self._bg = bg
        self._hover_bg = hover_bg if hover_bg else bg
        self._fg = fg
        self._text = text
        self._icon_text = icon_text
        self._command = command
        self._enabled = True

        self._draw(self._bg)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _draw(self, color):
        self.delete("all")
        # Bóng đổ nhẹ
        rounded_rect(self, 4, 4, self._cw-2, self._ch-2, r=self._r, fill=COLORS["shadow"], outline="")
        # Nút chính
        rounded_rect(self, 2, 2, self._cw-4, self._ch-4, r=self._r, fill=color, outline=color)

        cx, cy = self._cw // 2, self._ch // 2

        if self._icon_text:
            self.create_text(cx - 30, cy, text=self._icon_text, fill=self._fg, font=("DejaVu Sans", 16))
            self.create_text(cx + 10, cy, text=self._text, fill=self._fg, font=FONTS["h3"])
        else:
            self.create_text(cx, cy, text=self._text, fill=self._fg, font=FONTS["h3"])

    def _on_enter(self, _):
        if self._enabled:
            self._draw(self._hover_bg)

    def _on_leave(self, _):
        if self._enabled:
            self._draw(self._bg)

    def _on_click(self, _):
        if self._enabled and self._command:
            self._command()

    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        if enabled:
            self._draw(self._bg)
        else:
            self._draw(COLORS["disabled"])


class Ros2ControlApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Mecanum Robot Control Dashboard")

        w, h = 1050, 650
        self._center_window(w, h)
        self.root.configure(bg=COLORS["bg"])

        self.proc = None
        self._stop_checks = 0  # <--- thêm biến để escalate khi stop

        # --- Layout Chính: Chia đôi (Trái / Phải) ---
        container = tk.Frame(self.root, bg=COLORS["bg"])
        container.pack(fill="both", expand=True, padx=25, pady=25)

        # ================= TRÁI: THÔNG TIN ĐỒ ÁN =================
        self.left_panel = tk.Frame(container, bg=COLORS["card_bg"])
        self.left_panel.pack(side="left", fill="both", expand=True, padx=(0, 20))

        info_frame = tk.Frame(self.left_panel, bg=COLORS["card_bg"], padx=30, pady=30)
        info_frame.pack(fill="both", expand=True)

        tk.Label(info_frame, text="ĐỒ ÁN TỐT NGHIỆP", font=FONTS["h1"],
                 bg=COLORS["card_bg"], fg=COLORS["text_sub"]).pack(pady=(10, 5))

        tk.Label(info_frame, text="ĐỀ TÀI:", font=FONTS["h3"],
                 bg=COLORS["card_bg"], fg=COLORS["text_sub"]).pack(anchor="w", pady=(20, 0))

        topic_name = "THIẾT KẾ VÀ CHẾ TẠO MOBILE ROBOT\nSỬ DỤNG BÁNH XE MECANUM\nVẬN CHUYỂN HÀNG BÁM THEO NGƯỜI"
        tk.Label(info_frame, text=topic_name, font=FONTS["h2"],
                 bg=COLORS["card_bg"], fg=COLORS["primary"], justify="center").pack(pady=15)

        tk.Frame(info_frame, bg=COLORS["accent_line"], height=3).pack(fill="x", pady=15)

        details = tk.Frame(info_frame, bg=COLORS["card_bg"])
        details.pack(fill="x", pady=10)

        tk.Label(details, text="GVHD:", font=FONTS["serif_b"], bg=COLORS["card_bg"], fg=COLORS["text_main"]).grid(row=0, column=0, sticky="w")
        tk.Label(details, text="TS. Trần Vũ Hoàng", font=FONTS["serif"], bg=COLORS["card_bg"], fg=COLORS["text_main"]).grid(row=0, column=1, sticky="w", padx=15)

        tk.Label(details, text="Nhóm SV:", font=FONTS["serif_b"], bg=COLORS["card_bg"], fg=COLORS["text_main"]).grid(row=1, column=0, sticky="w", pady=(15, 5))

        sv_table = tk.Frame(info_frame, bg=COLORS["card_bg"])
        sv_table.pack(fill="x")

        tk.Label(sv_table, text="Họ và tên", font=FONTS["serif_b"], width=20, anchor="w", bg=COLORS["card_bg"]).grid(row=0, column=0)
        tk.Label(sv_table, text="MSSV", font=FONTS["serif_b"], width=15, anchor="w", bg=COLORS["card_bg"]).grid(row=0, column=1)

        tk.Label(sv_table, text="Vũ Tiến Phát", font=FONTS["serif"], width=20, anchor="w", bg=COLORS["card_bg"]).grid(row=1, column=0, pady=4)
        tk.Label(sv_table, text="21151309", font=FONTS["serif"], width=15, anchor="w", bg=COLORS["card_bg"]).grid(row=1, column=1, pady=4)

        tk.Label(sv_table, text="Vũ Quốc Khánh", font=FONTS["serif"], width=20, anchor="w", bg=COLORS["card_bg"]).grid(row=2, column=0, pady=4)
        tk.Label(sv_table, text="21151258", font=FONTS["serif"], width=15, anchor="w", bg=COLORS["card_bg"]).grid(row=2, column=1, pady=4)

        decor = tk.Frame(self.left_panel, bg=COLORS["accent_line"], width=6)
        decor.place(relx=1.0, rely=0, relheight=1.0, anchor="ne")

        # ================= PHẢI: BẢNG ĐIỀU KHIỂN =================
        self.right_panel = tk.Frame(container, bg=COLORS["bg"], width=320)
        self.right_panel.pack(side="right", fill="y")
        self.right_panel.pack_propagate(False)

        status_card = tk.Frame(self.right_panel, bg=COLORS["card_bg"], pady=20)
        status_card.pack(fill="x", pady=(0, 20))

        tk.Label(status_card, text="TRẠNG THÁI HỆ THỐNG", font=FONTS["h3"], bg=COLORS["card_bg"], fg=COLORS["text_sub"]).pack()

        self.status_var = tk.StringVar(value="SẴN SÀNG")
        self.lbl_status = tk.Label(status_card, textvariable=self.status_var,
                                   font=FONTS["h1"], bg=COLORS["card_bg"], fg=COLORS["text_sub"])
        self.lbl_status.pack(pady=10)

        self.led_canvas = tk.Canvas(status_card, width=30, height=30, bg=COLORS["card_bg"], highlightthickness=0)
        self.led_canvas.pack()
        self.led_id = self.led_canvas.create_oval(5, 5, 25, 25, fill="#D1D5DB", outline="")

        btn_area = tk.Frame(self.right_panel, bg=COLORS["bg"])
        btn_area.pack(fill="both", expand=True)

        self.btn_run = RoundedButton(
            btn_area, text="RUN",
            bg=COLORS["success"], hover_bg="#059669",
            icon_text="▶", width=320, height=80, radius=20,
            command=self.run_launch
        )
        self.btn_run.pack(pady=10)

        self.btn_stop = RoundedButton(
            btn_area, text="STOP",
            bg=COLORS["danger"], hover_bg="#DC2626",
            icon_text="■", width=320, height=80, radius=20,
            command=self.stop_launch
        )
        self.btn_stop.pack(pady=10)

        tk.Label(self.right_panel, text="Orange Pi 5 Plus Control Interface",
                 font=("DejaVu Sans", 9), bg=COLORS["bg"], fg=COLORS["disabled"]).pack(side="bottom")

        self._refresh_buttons()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2) - 40
        self.root.geometry(f'{width}x{height}+{int(x)}+{int(y)}')

    # ---------- LOGIC ĐIỀU KHIỂN ----------
    def _is_running(self):
        return self.proc is not None and self.proc.poll() is None

    def _refresh_buttons(self):
        running = self._is_running()

        self.btn_run.set_enabled(not running)
        self.btn_stop.set_enabled(running)

        if running:
            self.status_var.set("ĐANG CHẠY...")
            self.lbl_status.config(fg=COLORS["success"])
            self.led_canvas.itemconfig(self.led_id, fill=COLORS["success"])
        else:
            # bạn có thể đổi lại thành "SẴN SÀNG" nếu muốn
            self.status_var.set("ĐÃ DỪNG")
            self.lbl_status.config(fg=COLORS["text_sub"])
            self.led_canvas.itemconfig(self.led_id, fill="#D1D5DB")

    def run_launch(self):
        if self._is_running():
            return

        cmd = ["ros2", "launch", "mecanum_control", "mecanum.launch.py"]

        try:
            self.proc = subprocess.Popen(cmd, preexec_fn=os.setsid)
            self._refresh_buttons()

        except FileNotFoundError:
            messagebox.showerror("Lỗi", "Không tìm thấy lệnh 'ros2'.\nHãy chắc chắn bạn đã 'source' workspace.")
            self.proc = None
            self._refresh_buttons()
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể chạy launch file:\n{e}")
            self.proc = None
            self._refresh_buttons()

    # ====== FIX STOP: reset + có escalate để chắc chắn dừng ======
    def stop_launch(self):
        if not self._is_running():
            # đảm bảo reset để RUN bật lại
            self.proc = None
            self._refresh_buttons()
            return

        try:
            self.status_var.set("ĐANG DỪNG...")
            self.lbl_status.config(fg=COLORS["danger"])
            self.led_canvas.itemconfig(self.led_id, fill=COLORS["danger"])

            # 1) SIGINT = Ctrl + C
            os.killpg(os.getpgid(self.proc.pid), signal.SIGINT)

            # reset counter để escalate nếu cần
            self._stop_checks = 0

            # kiểm tra nhanh để cập nhật UI sớm
            self.root.after(300, self._after_stop_check)

        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể dừng process:\n{e}")
            # fallback reset
            self.proc = None
            self._refresh_buttons()

    def _after_stop_check(self):
        # nếu đã reset rồi
        if self.proc is None:
            self._refresh_buttons()
            return

        # nếu process đã chết
        if self.proc.poll() is not None:
            self.proc = None
            self._refresh_buttons()
            return

        # process vẫn sống -> escalate
        self._stop_checks += 1

        try:
            pgid = os.getpgid(self.proc.pid)

            # sau ~1.2s -> SIGTERM
            if self._stop_checks == 4:
                os.killpg(pgid, signal.SIGTERM)

            # sau ~2.4s -> SIGKILL
            if self._stop_checks == 8:
                os.killpg(pgid, signal.SIGKILL)

        except Exception:
            pass

        # tiếp tục polling
        self.root.after(300, self._after_stop_check)

    def on_close(self):
        if self._is_running():
            if messagebox.askyesno("Thoát", "Robot đang chạy. Bạn có muốn dừng và thoát?"):
                self.stop_launch()
                self.root.after(1200, self.root.destroy)
                return
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = Ros2ControlApp(root)
    root.mainloop()
