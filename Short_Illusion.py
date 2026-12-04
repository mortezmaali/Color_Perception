
"""
COLOR AFTERIMAGE ILLUSION
FULL-SCREEN YouTube Science Simulation

Generates a colorful landscape automatically.
Displays a complementary-color adapting image.
Then instantly switches to grayscale.

The image fills the entire screen.

Requires:
    Pillow
    Tkinter

Controls:
    SPACE   Pause / resume
    R       Restart
    RIGHT   Jump to grayscale reveal
    LEFT    Return to adapting image
    F       Toggle fullscreen
    ESC     Exit
"""

import tkinter as tk
import time
import math

from PIL import (
    Image,
    ImageDraw,
    ImageTk,
    ImageOps,
    ImageChops
)


# ==========================================
# SETTINGS
# ==========================================

W = 1280
H = 720

INTRO_END = 3.0
ADAPT_END = 20.0
REVEAL_END = 26.0
TOTAL_TIME = 30.0

FRAME_MS = 50

# How strongly we reverse color differences
CHROMA_STRENGTH = 1.55

BG = "#080D18"
WHITE = "#FFFFFF"
CYAN = "#67ECFF"
YELLOW = "#FFE078"


# ==========================================
# 1. GENERATE OUR OWN LANDSCAPE
# ==========================================

def create_scene():

    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)

    horizon = int(H * 0.55)

    # Sky gradient
    for y in range(horizon):

        t = y / horizon

        r = int(35 + 80*t)
        g = int(115 + 85*t)
        b = int(225 + 20*t)

        draw.line(
            (0, y, W, y),
            fill=(r, g, b)
        )

    # Grass gradient
    for y in range(horizon, H):

        t = (
            (y-horizon)
            / (H-horizon)
        )

        r = int(47 + 30*t)
        g = int(150 - 54*t)
        b = int(64 - 20*t)

        draw.line(
            (0, y, W, y),
            fill=(r, g, b)
        )

    # Sun
    draw.ellipse(
        (905, 82, 1030, 207),
        fill=(255, 226, 67)
    )

    # Clouds
    for cx, cy in [
        (215, 130),
        (740, 155),
        (1090, 260)
    ]:

        for dx, dy, radius in [
            (-45, 12, 37),
            (-14, -12, 48),
            (28, 8, 40),
            (61, 14, 30)
        ]:

            draw.ellipse(
                (
                    cx+dx-radius,
                    cy+dy-radius,
                    cx+dx+radius,
                    cy+dy+radius
                ),
                fill=(245, 246, 232)
            )

    # Mountains
    draw.polygon(
        [
            (0, 425),
            (270, 195),
            (555, 430)
        ],
        fill=(78, 128, 174)
    )

    draw.polygon(
        [
            (350, 430),
            (660, 175),
            (990, 440)
        ],
        fill=(58, 108, 159)
    )

    draw.polygon(
        [
            (810, 430),
            (1070, 240),
            (1280, 425)
        ],
        fill=(86, 141, 161)
    )

    # Snowcaps
    draw.polygon(
        [
            (222, 236),
            (270, 195),
            (322, 238)
        ],
        fill=(231, 240, 242)
    )

    draw.polygon(
        [
            (609, 218),
            (660, 175),
            (716, 220)
        ],
        fill=(236, 242, 244)
    )

    # Foreground grass
    draw.polygon(
        [
            (0, 476),
            (250, 402),
            (520, 468),
            (770, 412),
            (1030, 460),
            (1280, 414),
            (1280, 720),
            (0, 720)
        ],
        fill=(50, 158, 67)
    )

    # Lake
    draw.ellipse(
        (190, 480, 1110, 1050),
        fill=(40, 140, 213)
    )

    # Water ripples
    for i in range(22):

        yy = 510 + i*9

        xx = int(
            650 + 90*math.sin(i*1.35)
        )

        draw.line(
            (xx-54, yy, xx+54, yy),
            fill=(126, 210, 239),
            width=3
        )

    # Trees
    for tx, ty, s in [
        (105, 460, 1.2),
        (1150, 455, 1.45),
        (250, 500, 0.8),
        (1050, 505, 0.75)
    ]:

        trunk_width = 15*s

        draw.rectangle(
            (
                tx-trunk_width/2,
                ty,
                tx+trunk_width/2,
                ty+90*s
            ),
            fill=(115, 73, 49)
        )

        for dy, size in [
            (8, 77),
            (-38, 60),
            (-79, 40)
        ]:

            size *= s

            draw.polygon(
                [
                    (tx, ty+dy-size),
                    (
                        tx-size*0.73,
                        ty+dy+size*0.7
                    ),
                    (
                        tx+size*0.73,
                        ty+dy+size*0.7
                    )
                ],
                fill=(25, 116, 58)
            )

    # House
    draw.rectangle(
        (500, 410, 755, 575),
        fill=(230, 68, 61)
    )

    # Roof
    draw.polygon(
        [
            (470, 414),
            (626, 298),
            (784, 414)
        ],
        fill=(111, 49, 55)
    )

    # Door
    draw.rectangle(
        (611, 493, 672, 575),
        fill=(97, 55, 48)
    )

    # Windows
    for x0 in [530, 700]:

        draw.rectangle(
            (x0, 448, x0+35, 495),
            fill=(253, 221, 100)
        )

        draw.line(
            (x0+17, 448, x0+17, 495),
            fill=(93, 66, 45),
            width=4
        )

    # Flowers
    flowers = [
        (350, 540, (245, 57, 147)),
        (390, 575, (255, 205, 52)),
        (830, 545, (241, 66, 121)),
        (874, 583, (255, 211, 62)),
        (425, 610, (244, 71, 161)),
        (910, 612, (251, 183, 65))
    ]

    for x, y, color in flowers:

        draw.ellipse(
            (x-14, y-14, x+14, y+14),
            fill=color
        )

        draw.ellipse(
            (x-5, y-5, x+5, y+5),
            fill=(255, 240, 128)
        )

    return img


# ==========================================
# 2. CREATE COLOR AFTERIMAGE STIMULI
# ==========================================

def make_illusion_images(scene):

    # Final grayscale scene
    gray_l = ImageOps.grayscale(scene)

    grayscale = gray_l.convert("RGB")

    # Create a complementary-chroma image
    # around the scene's grayscale level.
    #
    # This helps preserve the scene's
    # luminance structure while reversing
    # its color differences.

    lut = [
        min(
            255,
            round(i*CHROMA_STRENGTH)
        )
        for i in range(256)
    ]

    channels = scene.split()

    inverted_channels = []

    for channel in channels:

        # Positive grayscale - channel
        pos = ImageChops.subtract(
            gray_l, channel
        ).point(lut)

        # Negative grayscale - channel
        neg = ImageChops.subtract(
            channel, gray_l
        ).point(lut)

        result = ImageChops.subtract(
            ImageChops.add(
                gray_l, pos
            ),
            neg
        )

        inverted_channels.append(result)

    adapting = Image.merge(
        "RGB",
        tuple(inverted_channels)
    )

    # Verify grayscale output
    assert all(
        r == g == b
        for r, g, b in grayscale.getdata()
    )

    print(
        "Grayscale verified: R = G = B"
    )

    return adapting, grayscale


# ==========================================
# 3. FULL-SCREEN ANIMATION
# ==========================================

class ColorAfterimage:

    def __init__(self):

        self.root = tk.Tk()

        self.root.title(
            "Can You See Colors That Aren't There?"
        )

        self.root.configure(bg=BG)

        self.fullscreen = False

        try:
            self.root.state("zoomed")
        except tk.TclError:
            self.root.attributes(
                "-fullscreen", True
            )
            self.fullscreen = True

        self.canvas = tk.Canvas(
            self.root,
            bg=BG,
            highlightthickness=0
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )

        # Create simulated scene
        scene = create_scene()

        (
            self.adapting,
            self.grayscale
        ) = make_illusion_images(scene)

        self.adapt_photo = None
        self.gray_photo = None

        self.render_size = (0, 0)

        self.elapsed = 0.0
        self.paused = False
        self.previous = time.monotonic()

        self.root.bind(
            "<Escape>", self.close
        )

        self.root.bind(
            "<space>", self.pause
        )

        self.root.bind(
            "<r>", self.restart
        )

        self.root.bind(
            "<R>", self.restart
        )

        self.root.bind(
            "<Right>", self.jump_to_reveal
        )

        self.root.bind(
            "<Left>", self.jump_to_adaptation
        )

        self.root.bind(
            "<f>", self.toggle_fullscreen
        )

        self.root.bind(
            "<F>", self.toggle_fullscreen
        )

        self.root.after(
            150, self.animate
        )

        self.root.mainloop()

    # ==================================
    # FIT IMAGE TO ENTIRE SCREEN
    # ==================================

    def prepare_images(self):

        sw = max(
            100, self.canvas.winfo_width()
        )

        sh = max(
            100, self.canvas.winfo_height()
        )

        size = (sw, sh)

        if size == self.render_size:
            return

        # COVER scaling:
        # fills the entire available screen.
        # The same crop is applied to both.
        adapt_full = ImageOps.fit(
            self.adapting,
            size,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5)
        )

        gray_full = ImageOps.fit(
            self.grayscale,
            size,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5)
        )

        self.adapt_photo = ImageTk.PhotoImage(
            adapt_full
        )

        self.gray_photo = ImageTk.PhotoImage(
            gray_full
        )

        self.render_size = size

    # ==================================
    # DRAW FIXATION DOT
    # ==================================

    def fixation_dot(self, cx, cy):

        c = self.canvas

        # Outer black circle
        c.create_oval(
            cx-11, cy-11,
            cx+11, cy+11,
            fill="#111111",
            outline="white",
            width=2
        )

        # Central white dot
        c.create_oval(
            cx-3, cy-3,
            cx+3, cy+3,
            fill="white",
            outline=""
        )

    # ==================================
    # TEXT HELPER
    # ==================================

    def text(
        self,
        x, y,
        message,
        size=20,
        color=WHITE,
        bold=False
    ):

        self.canvas.create_text(
            x, y,
            text=message,
            fill=color,
            font=(
                "Arial",
                size,
                "bold" if bold else "normal"
            )
        )

    # ==================================
    # DRAW
    # ==================================

    def draw(self):

        self.prepare_images()

        c = self.canvas

        c.delete("all")

        sw, sh = self.render_size

        cx = sw/2
        cy = sh/2

        t = self.elapsed

        if t < INTRO_END:
            phase = 0

        elif t < ADAPT_END:
            phase = 1

        elif t < REVEAL_END:
            phase = 2

        else:
            phase = 3

        # Choose the background image
        if phase <= 1:

            current_image = self.adapt_photo

        else:

            current_image = self.gray_photo

        # The image fills the WHOLE SCREEN
        c.create_image(
            0, 0,
            image=current_image,
            anchor="nw"
        )

        # Dark semi-transparent overlays are
        # approximated by solid canvas bands.
        c.create_rectangle(
            0, 0,
            sw, 120,
            fill="#101827",
            outline=""
        )

        c.create_rectangle(
            0, sh-115,
            sw, sh,
            fill="#101827",
            outline=""
        )

        # Fixation target
        if phase <= 2:
            self.fixation_dot(cx, cy)

        # ------------------------------
        # HEADLINE
        # ------------------------------

        if phase == 0:

            headline = (
                "CAN YOUR EYES SEE HIDDEN COLORS?"
            )

            subtitle = (
                "STARE AT THE WHITE DOT"
            )

            accent = CYAN

        elif phase == 1:

            headline = (
                "DON'T LOOK AWAY!"
            )

            remaining = math.ceil(
                ADAPT_END-t
            )

            subtitle = (
                f"COLOR REVEAL IN {remaining}"
            )

            accent = YELLOW

        elif phase == 2:

            headline = (
                "DO YOU SEE COLOR?"
            )

            subtitle = (
                "THIS IMAGE IS COMPLETELY GRAYSCALE!"
            )

            accent = CYAN

        else:

            headline = (
                "THE COLORS ARE NOT IN THE IMAGE!"
            )

            subtitle = (
                "EVERY GRAYSCALE PIXEL: R = G = B"
            )

            accent = YELLOW

        self.text(
            cx, 43,
            headline,
            29,
            WHITE,
            True
        )

        self.text(
            cx, 91,
            subtitle,
            20,
            accent,
            True
        )

        # ------------------------------
        # BOTTOM TEXT
        # ------------------------------

        if phase <= 1:

            bottom = (
                "KEEP YOUR EYES FIXED "
                "ON THE CENTER DOT"
            )

        elif phase == 2:

            bottom = (
                "KEEP LOOKING AT THE DOT!"
            )

        else:

            bottom = (
                "NEGATIVE COLOR AFTERIMAGE"
            )

        self.text(
            cx,
            sh-77,
            bottom,
            19,
            CYAN,
            True
        )

        # Timeline
        x0 = sw*0.20
        x1 = sw*0.80

        c.create_rectangle(
            x0, sh-32,
            x1, sh-23,
            fill="#354459",
            outline=""
        )

        p = min(
            1.0,
            t/TOTAL_TIME
        )

        c.create_rectangle(
            x0, sh-32,
            x0+(x1-x0)*p,
            sh-23,
            fill=accent,
            outline=""
        )

    # ==================================
    # CONTROLS
    # ==================================

    def pause(self, event=None):

        self.paused = not self.paused

        self.previous = time.monotonic()

    def restart(self, event=None):

        self.elapsed = 0.0
        self.paused = False

        self.previous = time.monotonic()

        self.draw()

    def jump_to_reveal(self, event=None):

        self.elapsed = ADAPT_END
        self.paused = True

        self.draw()

    def jump_to_adaptation(self, event=None):

        self.elapsed = INTRO_END
        self.paused = True

        self.draw()

    def toggle_fullscreen(self, event=None):

        self.fullscreen = not self.fullscreen

        self.root.attributes(
            "-fullscreen",
            self.fullscreen
        )

        self.render_size = (0, 0)

    def close(self, event=None):

        self.root.destroy()

    # ==================================
    # ANIMATION LOOP
    # ==================================

    def animate(self):

        now = time.monotonic()

        dt = min(
            0.2,
            max(0.0, now-self.previous)
        )

        self.previous = now

        if not self.paused:

            self.elapsed = (
                self.elapsed+dt
            ) % TOTAL_TIME

        self.draw()

        self.root.after(
            FRAME_MS,
            self.animate
        )


# ==========================================
# START
# ==========================================

if __name__ == "__main__":
    ColorAfterimage()
