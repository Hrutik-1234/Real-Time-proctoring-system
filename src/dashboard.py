import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import audio
import head_pose
import detection
import time
import threading
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# Brand & Theme Colors
BG_MAIN = "#0F0F16"          # Deep space dark
BG_CARD = "#161622"          # Matte slate panels
ACCENT_BLUE = "#00D2FF"      # Electric cyan for UI borders
TEXT_PRIMARY = "#FFFFFF"     # High-contrast white
TEXT_MUTED = "#8A8D9F"       # Muted gray for subtitles

COLOR_SECURE = "#00FF87"     # Emerald Green
COLOR_WARN = "#FFC107"       # Amber Gold
COLOR_VIOLATION = "#FF3366"  # Cyberpunk Pink-Red

class ProctorGuardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ProctorGuard - Intel-Optimized Proctoring Command Center")
        self.root.geometry("1200x780")
        self.root.configure(bg=BG_MAIN)
        
        # Graceful exit hook
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # State variables
        self.is_monitoring = False
        self.log_items = []
        self.xdata = list(range(200))
        self.ydata = [0] * 200
        
        # Setup modern dark styling
        self.style_setup()
        
        # Build UI layout
        self.create_widgets()
        
        # Start GUI polling loop
        self.tick_count = 0
        self.update_loop()
        
    def style_setup(self):
        # Configure tkinter font defaults
        self.font_title = ("Outfit", 18, "bold")
        self.font_header = ("Outfit", 14, "bold")
        self.font_body = ("Inter", 11)
        self.font_mono = ("SF Mono", 10, "bold")
        self.font_large_stat = ("SF Mono", 32, "bold")

    def create_widgets(self):
        # --- Top Navigation Bar ---
        top_bar = tk.Frame(self.root, bg=BG_CARD, height=60, bd=0, highlightthickness=1, highlightbackground="#222235")
        top_bar.pack(fill=tk.X, side=tk.TOP, padx=12, pady=(12, 6))
        top_bar.pack_propagate(False)
        
        # Logo & App Title
        title_lbl = tk.Label(top_bar, text="PROCTORGUARD", font=("Outfit", 16, "bold"), fg=ACCENT_BLUE, bg=BG_CARD)
        title_lbl.pack(side=tk.LEFT, padx=15)
        
        subtitle_lbl = tk.Label(top_bar, text="v1.0.0 (Intel Core Optimized)", font=("Inter", 9, "bold"), fg="#555770", bg=BG_CARD)
        subtitle_lbl.pack(side=tk.LEFT, padx=(5, 0))
        
        # Core system status pill
        self.status_pill = tk.Label(
            top_bar, 
            text="SYSTEM INACTIVE", 
            font=("Outfit", 10, "bold"), 
            bg="#222235", 
            fg=TEXT_MUTED, 
            padx=15, 
            pady=3,
            bd=0
        )
        self.status_pill.pack(side=tk.RIGHT, padx=15)

        # --- Main Workspace Division ---
        workspace = tk.Frame(self.root, bg=BG_MAIN)
        workspace.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)
        
        # Left Panel (Webcam + Dashboard controls)
        left_panel = tk.Frame(workspace, bg=BG_MAIN, width=650)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        left_panel.pack_propagate(False)
        
        # Right Panel (Embedded Graph + Telemetry Logs)
        right_panel = tk.Frame(workspace, bg=BG_MAIN, width=520)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        right_panel.pack_propagate(False)

        # --- LEFT PANEL: CAMERA VIEW CARD ---
        cam_card = tk.Frame(left_panel, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground="#222235")
        cam_card.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        
        cam_title_lbl = tk.Label(cam_card, text="LIVE MONITORING STREAM", font=self.font_header, fg=TEXT_PRIMARY, bg=BG_CARD)
        cam_title_lbl.pack(anchor=tk.W, padx=15, pady=(12, 6))
        
        # Webcam container Canvas
        self.cam_canvas = tk.Canvas(cam_card, width=620, height=440, bg="#0A0A10", bd=0, highlightthickness=0)
        self.cam_canvas.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)
        
        # Fallback placeholder text in canvas
        self.placeholder_text = self.cam_canvas.create_text(
            310, 220, 
            text="System Idle. Click Start Monitoring below to launch webcam.", 
            fill="#444655", 
            font=self.font_body,
            justify=tk.CENTER
        )
        
        # --- LEFT PANEL: CONTROLS PANEL ---
        controls_card = tk.Frame(left_panel, bg=BG_CARD, height=90, highlightthickness=1, highlightbackground="#222235")
        controls_card.pack(fill=tk.X, side=tk.BOTTOM, pady=(6, 0))
        controls_card.pack_propagate(False)
        
        self.btn_start = tk.Button(
            controls_card,
            text="START MONITORING",
            font=("Outfit", 11, "bold"),
            bg=BG_CARD,
            fg=COLOR_SECURE,
            activebackground=BG_CARD,
            activeforeground=COLOR_SECURE,
            highlightbackground="#222235",
            highlightcolor=COLOR_SECURE,
            relief="flat",
            bd=1,
            padx=20,
            cursor="hand2",
            command=self.start_monitoring
        )
        self.btn_start.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 6), pady=12)
        
        self.btn_stop = tk.Button(
            controls_card,
            text="STOP MONITORING",
            font=("Outfit", 11, "bold"),
            bg=BG_CARD,
            fg=COLOR_VIOLATION,
            activebackground=BG_CARD,
            activeforeground=COLOR_VIOLATION,
            highlightbackground="#222235",
            highlightcolor=COLOR_VIOLATION,
            relief="flat",
            bd=1,
            padx=20,
            cursor="hand2",
            state=tk.DISABLED,
            command=self.stop_monitoring
        )
        self.btn_stop.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 12), pady=12)

        # --- RIGHT PANEL: TELEMETRY & STATS ---
        telemetry_card = tk.Frame(right_panel, bg=BG_CARD, height=130, highlightthickness=1, highlightbackground="#222235")
        telemetry_card.pack(fill=tk.X, pady=(0, 6))
        telemetry_card.pack_propagate(False)
        
        # Sound Card Panel
        snd_panel = tk.Frame(telemetry_card, bg=BG_CARD)
        snd_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=10)
        tk.Label(snd_panel, text="AUDIO INPUT (RMS)", font=("Outfit", 9, "bold"), fg=TEXT_MUTED, bg=BG_CARD).pack(anchor=tk.W)
        self.lbl_sound = tk.Label(snd_panel, text="0.0", font=self.font_large_stat, fg=ACCENT_BLUE, bg=BG_CARD)
        self.lbl_sound.pack(anchor=tk.W, pady=2)
        
        # Divider
        tk.Frame(telemetry_card, bg="#222235", width=1).pack(side=tk.LEFT, fill=tk.Y, pady=15)
        
        # Head Yaw Panel
        yaw_panel = tk.Frame(telemetry_card, bg=BG_CARD)
        yaw_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=10)
        tk.Label(yaw_panel, text="HEAD YAW (L / R)", font=("Outfit", 9, "bold"), fg=TEXT_MUTED, bg=BG_CARD).pack(anchor=tk.W)
        self.lbl_yaw = tk.Label(yaw_panel, text="0°", font=self.font_large_stat, fg=TEXT_PRIMARY, bg=BG_CARD)
        self.lbl_yaw.pack(anchor=tk.W, pady=2)
        
        # Divider
        tk.Frame(telemetry_card, bg="#222235", width=1).pack(side=tk.LEFT, fill=tk.Y, pady=15)
        
        # Head Pitch Panel
        pitch_panel = tk.Frame(telemetry_card, bg=BG_CARD)
        pitch_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=10)
        tk.Label(pitch_panel, text="HEAD PITCH (U / D)", font=("Outfit", 9, "bold"), fg=TEXT_MUTED, bg=BG_CARD).pack(anchor=tk.W)
        self.lbl_pitch = tk.Label(pitch_panel, text="0°", font=self.font_large_stat, fg=TEXT_PRIMARY, bg=BG_CARD)
        self.lbl_pitch.pack(anchor=tk.W, pady=2)

        # --- RIGHT PANEL: PLOT GRAPH ---
        graph_card = tk.Frame(right_panel, bg=BG_CARD, height=270, highlightthickness=1, highlightbackground="#222235")
        graph_card.pack(fill=tk.X, pady=6)
        graph_card.pack_propagate(False)
        
        graph_title = tk.Label(graph_card, text="SUSPICION INTENSITY MATRIX", font=self.font_header, fg=TEXT_PRIMARY, bg=BG_CARD)
        graph_title.pack(anchor=tk.W, padx=15, pady=(10, 2))
        
        # Embed Matplotlib Figure
        self.fig = Figure(figsize=(5, 2.1), dpi=100, facecolor=BG_CARD)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor(BG_CARD)
        self.ax.set_xlim(0, 200)
        self.ax.set_ylim(0, 1)
        
        # Color borders and ticks to match dark theme
        self.ax.tick_params(colors=TEXT_MUTED, labelsize=7)
        self.ax.spines['bottom'].set_color("#222235")
        self.ax.spines['top'].set_color("#222235")
        self.ax.spines['left'].set_color("#222235")
        self.ax.spines['right'].set_color("#222235")
        self.ax.grid(True, color="#222232", linestyle="--", linewidth=0.5)
        
        # Dynamic Neo-neon Pink/Red plot line
        self.plot_line, = self.ax.plot(self.xdata, self.ydata, color="#FF0055", linewidth=1.5)
        
        self.canvas_graph = FigureCanvasTkAgg(self.fig, master=graph_card)
        self.canvas_graph.draw()
        self.canvas_graph.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        # --- RIGHT PANEL: AUDIT LOG PANEL ---
        log_card = tk.Frame(right_panel, bg=BG_CARD, highlightthickness=1, highlightbackground="#222235")
        log_card.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        
        log_title = tk.Label(log_card, text="REAL-TIME TELEMETRY AUDIT LOG", font=self.font_header, fg=TEXT_PRIMARY, bg=BG_CARD)
        log_title.pack(anchor=tk.W, padx=15, pady=(12, 4))
        
        # Log Listbox with Dark theme scrollbar
        log_frame = tk.Frame(log_card, bg=BG_CARD)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        
        scrollbar = tk.Scrollbar(log_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log_box = tk.Listbox(
            log_frame, 
            bg="#0B0B11", 
            fg=TEXT_MUTED, 
            bd=0, 
            font=self.font_mono,
            highlightthickness=1,
            highlightbackground="#222235",
            selectbackground="#222235",
            yscrollcommand=scrollbar.set
        )
        self.log_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_box.yview)
        
        # Add welcome log item
        self.log_event("SYSTEM", "ProctorGuard loaded and secure. Standing by...")

    def log_event(self, source, message):
        timestamp = time.strftime("%H:%M:%S")
        event_str = f"[{timestamp}] [{source.upper()}] {message}"
        self.log_box.insert(tk.END, event_str)
        self.log_box.see(tk.END)  # Autoscroll
        
        # Keep log size bounded
        if self.log_box.size() > 100:
            self.log_box.delete(0)

    def start_monitoring(self):
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.btn_start.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        
        self.status_pill.config(text="MONITORING ACTIVE", bg="#003D1E", fg=COLOR_SECURE)
        self.log_event("SYSTEM", "Initializing camera and microphone subsystems...")
        
        # Clear Matplotlib data
        self.ydata = [0] * 200
        self.plot_line.set_ydata(self.ydata)
        self.canvas_graph.draw()
        
        # Boot workers safely (dynamic callbacks and Intel optimizations take effect here)
        audio.start_audio()
        head_pose.start_pose(resize_width=320, fps_limit=18)  # Capped at 18FPS for MacBook Pro 2015!
        
        self.log_event("AUDIO", "Sound capture online (dynamic block rates).")
        self.log_event("VISION", "MediaPipe facial contour tracking online.")

    def stop_monitoring(self):
        if not self.is_monitoring:
            return
        
        self.is_monitoring = False
        self.btn_start.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)
        
        self.status_pill.config(text="SYSTEM INACTIVE", bg="#222235", fg=TEXT_MUTED)
        self.log_event("SYSTEM", "Stopping and releasing sensor subsystems...")
        
        # Stop workers cleanly
        audio.stop_audio()
        head_pose.stop_pose()
        
        # Clear UI placeholders
        self.lbl_sound.config(text="0.0", fg=ACCENT_BLUE)
        self.lbl_yaw.config(text="0°", fg=TEXT_PRIMARY)
        self.lbl_pitch.config(text="0°", fg=TEXT_PRIMARY)
        
        # Reset camera Canvas
        self.cam_canvas.delete("all")
        self.placeholder_text = self.cam_canvas.create_text(
            310, 220, 
            text="System Idle. Click Start Monitoring below to launch webcam.", 
            fill="#444655", 
            font=self.font_body,
            justify=tk.CENTER
        )
        self.log_event("SYSTEM", "Command Center returned to secure stand-by mode.")

    def update_loop(self):
        """Main Tkinter update loop. Runs safe updates on the main GUI thread."""
        self.tick_count += 1
        
        if self.is_monitoring:
            # 1. Update Camera Stream
            frame = None
            with head_pose._lock:
                if head_pose.LATEST_FRAME is not None:
                    frame = head_pose.LATEST_FRAME.copy()
            
            if frame is not None:
                # Resize the high-res annotated frame cleanly to fit Tkinter Canvas
                img = Image.fromarray(frame)
                img = img.resize((620, 415), Image.Resampling.LANCZOS)
                self.photo = ImageTk.PhotoImage(image=img)
                
                # Render to canvas
                self.cam_canvas.delete("all")
                self.cam_canvas.create_image(0, 12, anchor=tk.NW, image=self.photo)
            
            # 2. Update Telemetry Panels (every 3 ticks / ~90ms to keep CPU light)
            if self.tick_count % 3 == 0:
                with audio._lock:
                    sound_amp = audio.SOUND_AMPLITUDE
                    audio_cheat = audio.AUDIO_CHEAT
                    
                with head_pose._lock:
                    yaw = head_pose.y
                    pitch = head_pose.x
                    x_axis_cheat = head_pose.X_AXIS_CHEAT
                    y_axis_cheat = head_pose.Y_AXIS_CHEAT
                    
                # Format numbers
                self.lbl_sound.config(text=f"{sound_amp:.1f}")
                self.lbl_yaw.config(text=f"{int(yaw)}°")
                self.lbl_pitch.config(text=f"{int(pitch)}°")
                
                # Highlight telemetry if warning is flagged
                if audio_cheat:
                    self.lbl_sound.config(fg=COLOR_WARN)
                else:
                    self.lbl_sound.config(fg=ACCENT_BLUE)
                    
                if x_axis_cheat:
                    self.lbl_yaw.config(fg=COLOR_WARN)
                else:
                    self.lbl_yaw.config(fg=TEXT_PRIMARY)
                    
                if y_axis_cheat:
                    self.lbl_pitch.config(fg=COLOR_WARN)
                else:
                    self.lbl_pitch.config(fg=TEXT_PRIMARY)

            # 3. Update Proctor Logic & Embedded Matplotlib (every 6 ticks / ~180ms)
            if self.tick_count % 6 == 0:
                # Process the mathematical cheat calculation
                percentage, cheat_status = detection.process()
                
                # Push value to Matplotlib data list
                self.ydata.pop(0)
                self.ydata.append(percentage)
                
                # Update line representation and redraw canvas safely
                self.plot_line.set_ydata(self.ydata)
                self.canvas_graph.draw_idle()
                
                # Dynamic visual alarm adjustments based on severity
                if cheat_status:
                    self.status_pill.config(text="VIOLATION DETECTED", bg="#4D0B1A", fg=COLOR_VIOLATION)
                    self.log_event("VIOLATION", f"Suspicion index critical: {percentage:.2f}!")
                elif percentage > 0.15:
                    self.status_pill.config(text="WARNING", bg="#4A2E05", fg=COLOR_WARN)
                    
                    # Highlight sub-alarms in log
                    with audio._lock:
                        audio_cheat = audio.AUDIO_CHEAT
                    with head_pose._lock:
                        x_cheat = head_pose.X_AXIS_CHEAT
                        y_cheat = head_pose.Y_AXIS_CHEAT
                        
                    alert_reasons = []
                    if audio_cheat: alert_reasons.append("Audio Threshold Breached")
                    if x_cheat: alert_reasons.append("Off-Center Eye/Head Gaze (Horizontal)")
                    if y_cheat: alert_reasons.append("Head Angle Deflection (Vertical)")
                    
                    self.log_event("ALERT", f"Elevated suspicion: {percentage:.2f} | Reason: {', '.join(alert_reasons)}")
                else:
                    self.status_pill.config(text="MONITORING ACTIVE", bg="#003D1E", fg=COLOR_SECURE)
                    
        # Reschedule next tick (30ms loop rate for fluid canvas rendering, ~33 FPS)
        self.root.after(30, self.update_loop)

    def on_closing(self):
        """Called when closing the dashboard window. Gracefully releases all background threads."""
        if messagebox.askokcancel("Quit", "Do you want to exit ProctorGuard? This will terminate proctoring."):
            self.stop_monitoring()
            self.root.destroy()

def run_app():
    root = tk.Tk()
    app = ProctorGuardApp(root)
    root.mainloop()

if __name__ == "__main__":
    run_app()
