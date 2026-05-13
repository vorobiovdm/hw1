import sys
import cv2
import time
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk


class VideoApp:
    def __init__(self, root, source):
        self.root = root
        self.root.title("Task 1 - OpenCV Video Player")
        self.root.geometry("1000x700")
        self.root.configure(bg="#ececec")

        self.cap = cv2.VideoCapture(source)
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open source: {source}")

        fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.fps = fps if fps > 1 else 30
        self.frame_time = 1 / self.fps
        self.last_frame_time = time.perf_counter()

        self.points = []
        self.current_frame = None
        self.running = True

        self.video_label = tk.Label(root, bg="black", cursor="crosshair")
        self.video_label.pack(padx=10, pady=10, fill="both", expand=True)

        control_frame = tk.Frame(root, bg="#ececec")
        control_frame.pack(fill="x", padx=10, pady=10)

        tk.Button(
            control_frame,
            text="Reset points (C)",
            font=("Arial", 12),
            width=18,
            command=self.clear_points
        ).pack(side="left", padx=5)

        tk.Button(
            control_frame,
            text="Open file",
            font=("Arial", 12),
            width=12,
            command=self.open_file
        ).pack(side="left", padx=5)

        tk.Button(
            control_frame,
            text="Exit (Q / Esc)",
            font=("Arial", 12),
            width=15,
            command=self.close
        ).pack(side="right", padx=5)

        tk.Label(
            root,
            text="Mouse click = add point | C = clear | Q / ESC = exit",
            font=("Arial", 11),
            bg="#ececec"
        ).pack(pady=(0, 10))

        self.video_label.bind("<Button-1>", self.on_click)
        self.root.bind("<Key>", self.on_key)

        self.update_frame()

    def clear_points(self):
        self.points.clear()

    def open_file(self):
        filename = filedialog.askopenfilename(
            title="Select video",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv"),
                ("All files", "*.*"),
            ]
        )

        if filename:
            cap = cv2.VideoCapture(filename)
            if cap.isOpened():
                self.cap.release()
                self.cap = cap
                self.points.clear()

                fps = self.cap.get(cv2.CAP_PROP_FPS)
                self.fps = fps if fps > 1 else 30
                self.frame_time = 1 / self.fps

    def on_click(self, event):
        if self.current_frame is None:
            return

        label_w = self.video_label.winfo_width()
        label_h = self.video_label.winfo_height()

        h, w = self.current_frame.shape[:2]

        scale = min(label_w / w, label_h / h)

        shown_w = int(w * scale)
        shown_h = int(h * scale)

        offset_x = (label_w - shown_w) // 2
        offset_y = (label_h - shown_h) // 2

        x = event.x - offset_x
        y = event.y - offset_y

        if x < 0 or y < 0 or x >= shown_w or y >= shown_h:
            return

        real_x = int(x / scale)
        real_y = int(y / scale)

        self.points.append((real_x, real_y))

    def on_key(self, event):
        key = event.keysym.lower()

        if key == "c":
            self.clear_points()
        elif key in ("q", "escape"):
            self.close()

    def draw_points(self, frame):
        for x, y in self.points:
            size = 12

            cv2.rectangle(
                frame,
                (x - size, y - size),
                (x + size, y + size),
                (0, 255, 0),
                2
            )

            cv2.drawMarker(
                frame,
                (x, y),
                (0, 0, 255),
                markerType=cv2.MARKER_CROSS,
                markerSize=20,
                thickness=2
            )

        return frame

    def update_frame(self):
        if not self.running:
            return

        now = time.perf_counter()
        if now - self.last_frame_time < self.frame_time:
            self.root.after(1, self.update_frame)
            return

        self.last_frame_time = now

        ret, frame = self.cap.read()

        if not ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()

            if not ret:
                self.root.after(10, self.update_frame)
                return

        self.current_frame = frame
        frame = self.draw_points(frame)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        label_w = max(self.video_label.winfo_width(), 800)
        label_h = max(self.video_label.winfo_height(), 600)

        h, w = frame_rgb.shape[:2]
        scale = min(label_w / w, label_h / h)

        new_w = int(w * scale)
        new_h = int(h * scale)

        # INTER_AREA быстрее и качественно уменьшает
        resized = cv2.resize(
            frame_rgb,
            (new_w, new_h),
            interpolation=cv2.INTER_AREA
        )

        imgtk = ImageTk.PhotoImage(Image.fromarray(resized))

        self.video_label.imgtk = imgtk
        self.video_label.configure(image=imgtk)

        self.root.after(1, self.update_frame)

    def close(self):
        self.running = False

        if self.cap.isOpened():
            self.cap.release()

        self.root.destroy()


def parse_source():
    if len(sys.argv) <= 1:
        return 0

    arg = sys.argv[1]

    if arg == "--camera":
        return 0

    return arg


def main():
    root = tk.Tk()
    app = VideoApp(root, parse_source())
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()