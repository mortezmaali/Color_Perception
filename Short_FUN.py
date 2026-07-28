import cv2
import numpy as np
import math
import time
import platform


# ============================================================
# MOTION-INDUCED BLINDNESS ILLUSION
#
# Stare at the center fixation mark.
# One or more yellow dots may temporarily disappear,
# even though the program never removes them.
#
# Controls:
#   ESC or Q = exit
#   F        = toggle fullscreen
#   R        = restart the experience
# ============================================================


# ============================================================
# USER SETTINGS
# ============================================================

WINDOW_NAME = "Motion-Induced Blindness"

# Internal rendering resolution.
# The window itself will be displayed full-screen.
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720

FPS = 60

START_FULLSCREEN = True

# Length of each section in seconds
INTRO_DURATION = 2.5
INSTRUCTION_DURATION = 2.5
EXPERIMENT_DURATION = 30.0
REVEAL_DURATION = 3.5
ENDING_DURATION = 3.0

# Rotating cross pattern
CROSS_SPACING = 48
CROSS_ARM_LENGTH = 7
CROSS_THICKNESS = 2
ROTATION_SPEED_DEGREES = 24.0

# Peripheral yellow dots
DOT_RADIUS = 11
DOT_DISTANCE_FROM_CENTER = 175

# Fixation mark
FIXATION_ARM_LENGTH = 13
FIXATION_THICKNESS = 3

# BGR colors used by OpenCV
BACKGROUND_CENTER_COLOR = np.array([38, 25, 18], dtype=np.float32)
BACKGROUND_EDGE_COLOR = np.array([12, 8, 7], dtype=np.float32)

CROSS_COLOR = (225, 125, 35)
CROSS_SECONDARY_COLOR = (180, 95, 25)

YELLOW_DOT_COLOR = (0, 245, 255)
YELLOW_DOT_HIGHLIGHT = (150, 255, 255)

FIXATION_COLOR = (245, 245, 245)
FIXATION_CENTER_COLOR = (30, 30, 30)

TEXT_COLOR = (245, 245, 245)
MUTED_TEXT_COLOR = (195, 195, 195)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_total_duration():
    return (
        INTRO_DURATION
        + INSTRUCTION_DURATION
        + EXPERIMENT_DURATION
        + REVEAL_DURATION
        + ENDING_DURATION
    )


def create_background(width, height):
    """
    Create a dark radial background once and reuse it.
    """

    y_coordinates, x_coordinates = np.mgrid[
        0:height,
        0:width
    ].astype(np.float32)

    center_x = width / 2.0
    center_y = height / 2.0

    normalized_x = (x_coordinates - center_x) / (width * 0.72)
    normalized_y = (y_coordinates - center_y) / (height * 0.78)

    distance = np.sqrt(
        normalized_x ** 2
        + normalized_y ** 2
    )

    blend = np.clip(distance, 0.0, 1.0)[..., np.newaxis]

    background = (
        BACKGROUND_CENTER_COLOR * (1.0 - blend)
        + BACKGROUND_EDGE_COLOR * blend
    )

    return np.clip(background, 0, 255).astype(np.uint8)


def create_cross_grid(width, height, spacing):
    """
    Create a grid larger than the screen so the rotating pattern
    always covers the complete image.
    """

    diagonal = math.sqrt(width ** 2 + height ** 2)
    extent = int(diagonal / 2.0) + spacing * 3

    coordinates = []

    y_value = -extent

    while y_value <= extent:
        x_value = -extent

        while x_value <= extent:
            coordinates.append((x_value, y_value))
            x_value += spacing

        y_value += spacing

    return np.asarray(coordinates, dtype=np.float32)


def rotate_grid(points, angle_degrees, center_x, center_y):
    """
    Rotate all grid coordinates using vectorized NumPy operations.
    """

    angle_radians = math.radians(angle_degrees)

    cosine = math.cos(angle_radians)
    sine = math.sin(angle_radians)

    rotated_x = (
        cosine * points[:, 0]
        - sine * points[:, 1]
        + center_x
    )

    rotated_y = (
        sine * points[:, 0]
        + cosine * points[:, 1]
        + center_y
    )

    return rotated_x, rotated_y


def draw_rotating_crosses(
    frame,
    grid_points,
    angle_degrees,
    center_x,
    center_y
):
    """
    Draw the rotating blue cross field.
    """

    rotated_x, rotated_y = rotate_grid(
        grid_points,
        angle_degrees,
        center_x,
        center_y
    )

    margin = CROSS_ARM_LENGTH + 3

    visible_mask = (
        (rotated_x >= -margin)
        & (rotated_x < FRAME_WIDTH + margin)
        & (rotated_y >= -margin)
        & (rotated_y < FRAME_HEIGHT + margin)
    )

    visible_x = rotated_x[visible_mask].astype(np.int32)
    visible_y = rotated_y[visible_mask].astype(np.int32)

    for index, (x_position, y_position) in enumerate(
        zip(visible_x, visible_y)
    ):
        if index % 2 == 0:
            color = CROSS_COLOR
        else:
            color = CROSS_SECONDARY_COLOR

        cv2.line(
            frame,
            (
                x_position - CROSS_ARM_LENGTH,
                y_position
            ),
            (
                x_position + CROSS_ARM_LENGTH,
                y_position
            ),
            color,
            CROSS_THICKNESS,
            cv2.LINE_AA
        )

        cv2.line(
            frame,
            (
                x_position,
                y_position - CROSS_ARM_LENGTH
            ),
            (
                x_position,
                y_position + CROSS_ARM_LENGTH
            ),
            color,
            CROSS_THICKNESS,
            cv2.LINE_AA
        )


def calculate_dot_positions(center_x, center_y):
    """
    Position three dots in a triangle around the fixation mark.
    """

    angles_degrees = (-90, 30, 150)

    positions = []

    for angle_degrees in angles_degrees:
        angle_radians = math.radians(angle_degrees)

        x_position = int(
            center_x
            + DOT_DISTANCE_FROM_CENTER
            * math.cos(angle_radians)
        )

        y_position = int(
            center_y
            + DOT_DISTANCE_FROM_CENTER
            * math.sin(angle_radians)
        )

        positions.append((x_position, y_position))

    return positions


def draw_yellow_dots(frame, dot_positions):
    """
    Draw all three stationary yellow dots.

    Important: this function is called in every frame.
    The dots are never removed during the experiment.
    """

    for x_position, y_position in dot_positions:
        # Dark outline
        cv2.circle(
            frame,
            (x_position, y_position),
            DOT_RADIUS + 4,
            (8, 8, 8),
            -1,
            cv2.LINE_AA
        )

        # Main dot
        cv2.circle(
            frame,
            (x_position, y_position),
            DOT_RADIUS,
            YELLOW_DOT_COLOR,
            -1,
            cv2.LINE_AA
        )

        # Small highlight
        cv2.circle(
            frame,
            (
                x_position - DOT_RADIUS // 3,
                y_position - DOT_RADIUS // 3
            ),
            max(2, DOT_RADIUS // 4),
            YELLOW_DOT_HIGHLIGHT,
            -1,
            cv2.LINE_AA
        )


def draw_fixation_mark(frame, center_x, center_y):
    """
    Draw the central fixation cross.
    """

    # Dark outline behind the cross
    cv2.line(
        frame,
        (
            center_x - FIXATION_ARM_LENGTH - 2,
            center_y
        ),
        (
            center_x + FIXATION_ARM_LENGTH + 2,
            center_y
        ),
        (0, 0, 0),
        FIXATION_THICKNESS + 4,
        cv2.LINE_AA
    )

    cv2.line(
        frame,
        (
            center_x,
            center_y - FIXATION_ARM_LENGTH - 2
        ),
        (
            center_x,
            center_y + FIXATION_ARM_LENGTH + 2
        ),
        (0, 0, 0),
        FIXATION_THICKNESS + 4,
        cv2.LINE_AA
    )

    # White fixation cross
    cv2.line(
        frame,
        (
            center_x - FIXATION_ARM_LENGTH,
            center_y
        ),
        (
            center_x + FIXATION_ARM_LENGTH,
            center_y
        ),
        FIXATION_COLOR,
        FIXATION_THICKNESS,
        cv2.LINE_AA
    )

    cv2.line(
        frame,
        (
            center_x,
            center_y - FIXATION_ARM_LENGTH
        ),
        (
            center_x,
            center_y + FIXATION_ARM_LENGTH
        ),
        FIXATION_COLOR,
        FIXATION_THICKNESS,
        cv2.LINE_AA
    )

    # Dark center makes fixation easier
    cv2.circle(
        frame,
        (center_x, center_y),
        3,
        FIXATION_CENTER_COLOR,
        -1,
        cv2.LINE_AA
    )


def draw_centered_text(
    frame,
    text,
    baseline_y,
    font_scale=1.0,
    thickness=2,
    color=TEXT_COLOR
):
    """
    Draw centered text with a dark outline.
    """

    font = cv2.FONT_HERSHEY_SIMPLEX

    (text_width, text_height), _ = cv2.getTextSize(
        text,
        font,
        font_scale,
        thickness
    )

    x_position = (
        frame.shape[1] - text_width
    ) // 2

    # Shadow/outline
    cv2.putText(
        frame,
        text,
        (x_position + 3, baseline_y + 3),
        font,
        font_scale,
        (0, 0, 0),
        thickness + 3,
        cv2.LINE_AA
    )

    cv2.putText(
        frame,
        text,
        (x_position, baseline_y),
        font,
        font_scale,
        color,
        thickness,
        cv2.LINE_AA
    )


def draw_translucent_text_panel(
    frame,
    top_y,
    bottom_y,
    opacity=0.58
):
    """
    Add a subtle dark panel behind instructions.
    """

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (0, top_y),
        (FRAME_WIDTH, bottom_y),
        (5, 5, 5),
        -1
    )

    cv2.addWeighted(
        overlay,
        opacity,
        frame,
        1.0 - opacity,
        0,
        frame
    )


def get_timeline_section(loop_time):
    """
    Return the current section, local time, and duration.
    """

    current_start = 0.0

    sections = [
        ("intro", INTRO_DURATION),
        ("instructions", INSTRUCTION_DURATION),
        ("experiment", EXPERIMENT_DURATION),
        ("reveal", REVEAL_DURATION),
        ("ending", ENDING_DURATION)
    ]

    for section_name, section_duration in sections:
        section_end = current_start + section_duration

        if loop_time < section_end:
            return (
                section_name,
                loop_time - current_start,
                section_duration
            )

        current_start = section_end

    return "ending", ENDING_DURATION, ENDING_DURATION


def render_frame(
    loop_time,
    absolute_time,
    background,
    grid_points,
    dot_positions
):
    """
    Render one complete video frame.
    """

    section_name, section_time, section_duration = (
        get_timeline_section(loop_time)
    )

    frame = background.copy()

    center_x = FRAME_WIDTH // 2
    center_y = FRAME_HEIGHT // 2

    # During the reveal, stop the pattern to demonstrate that
    # all yellow dots remain on screen.
    experiment_end_time = (
        INTRO_DURATION
        + INSTRUCTION_DURATION
        + EXPERIMENT_DURATION
    )

    if section_name == "reveal" or section_name == "ending":
        angle_degrees = (
            experiment_end_time
            * ROTATION_SPEED_DEGREES
        )
    else:
        angle_degrees = (
            absolute_time
            * ROTATION_SPEED_DEGREES
        )

    draw_rotating_crosses(
        frame,
        grid_points,
        angle_degrees,
        center_x,
        center_y
    )

    # The yellow dots are drawn in every section.
    draw_yellow_dots(
        frame,
        dot_positions
    )

    draw_fixation_mark(
        frame,
        center_x,
        center_y
    )

    # --------------------------------------------------------
    # INTRO
    # --------------------------------------------------------

    if section_name == "intro":
        draw_translucent_text_panel(
            frame,
            0,
            125
        )

        draw_centered_text(
            frame,
            "THE YELLOW DOTS MAY DISAPPEAR",
            58,
            font_scale=1.05,
            thickness=3
        )

        draw_centered_text(
            frame,
            "But the video never removes them",
            100,
            font_scale=0.65,
            thickness=2,
            color=MUTED_TEXT_COLOR
        )

    # --------------------------------------------------------
    # INSTRUCTIONS
    # --------------------------------------------------------

    elif section_name == "instructions":
        draw_translucent_text_panel(
            frame,
            0,
            125
        )

        draw_centered_text(
            frame,
            "STARE ONLY AT THE CENTER CROSS",
            58,
            font_scale=1.02,
            thickness=3
        )

        draw_centered_text(
            frame,
            "Try not to move your eyes",
            100,
            font_scale=0.68,
            thickness=2,
            color=MUTED_TEXT_COLOR
        )

    # --------------------------------------------------------
    # ACTIVE EXPERIMENT
    # --------------------------------------------------------

    elif section_name == "experiment":
        seconds_remaining = max(
            1,
            int(math.ceil(
                section_duration - section_time
            ))
        )

        draw_translucent_text_panel(
            frame,
            0,
            92,
            opacity=0.42
        )

        draw_centered_text(
            frame,
            "KEEP STARING AT THE CENTER",
            55,
            font_scale=0.82,
            thickness=2
        )

        draw_centered_text(
            frame,
            str(seconds_remaining),
            FRAME_HEIGHT - 38,
            font_scale=0.72,
            thickness=2,
            color=MUTED_TEXT_COLOR
        )

    # --------------------------------------------------------
    # REVEAL
    # --------------------------------------------------------

    elif section_name == "reveal":
        draw_translucent_text_panel(
            frame,
            0,
            128
        )

        draw_centered_text(
            frame,
            "ALL THREE DOTS WERE ALWAYS THERE",
            59,
            font_scale=1.0,
            thickness=3
        )

        draw_centered_text(
            frame,
            "The program never made them disappear",
            103,
            font_scale=0.66,
            thickness=2,
            color=MUTED_TEXT_COLOR
        )

    # --------------------------------------------------------
    # ENDING
    # --------------------------------------------------------

    else:
        draw_translucent_text_panel(
            frame,
            0,
            135
        )

        draw_centered_text(
            frame,
            "HOW MANY DISAPPEARED FOR YOU?",
            62,
            font_scale=1.02,
            thickness=3
        )

        draw_centered_text(
            frame,
            "The experiment will restart automatically",
            108,
            font_scale=0.62,
            thickness=2,
            color=MUTED_TEXT_COLOR
        )

    return frame


def set_fullscreen(enabled):
    """
    Toggle OpenCV fullscreen mode.
    """

    if enabled:
        cv2.setWindowProperty(
            WINDOW_NAME,
            cv2.WND_PROP_FULLSCREEN,
            cv2.WINDOW_FULLSCREEN
        )
    else:
        cv2.setWindowProperty(
            WINDOW_NAME,
            cv2.WND_PROP_FULLSCREEN,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            WINDOW_NAME,
            FRAME_WIDTH,
            FRAME_HEIGHT
        )


# ============================================================
# MAIN PROGRAM
# ============================================================

def main():
    background = create_background(
        FRAME_WIDTH,
        FRAME_HEIGHT
    )

    grid_points = create_cross_grid(
        FRAME_WIDTH,
        FRAME_HEIGHT,
        CROSS_SPACING
    )

    center_x = FRAME_WIDTH // 2
    center_y = FRAME_HEIGHT // 2

    dot_positions = calculate_dot_positions(
        center_x,
        center_y
    )

    total_duration = get_total_duration()

    cv2.namedWindow(
        WINDOW_NAME,
        cv2.WINDOW_NORMAL
    )

    first_frame = render_frame(
        loop_time=0.0,
        absolute_time=0.0,
        background=background,
        grid_points=grid_points,
        dot_positions=dot_positions
    )

    cv2.imshow(
        WINDOW_NAME,
        first_frame
    )

    fullscreen_enabled = START_FULLSCREEN
    set_fullscreen(fullscreen_enabled)

    print()
    print("Motion-induced blindness illusion is running.")
    print("Stare continuously at the center cross.")
    print()
    print("Controls:")
    print("  ESC or Q = quit")
    print("  F        = toggle fullscreen")
    print("  R        = restart")
    print()

    program_start_time = time.perf_counter()
    previous_frame_time = program_start_time

    target_frame_interval = 1.0 / FPS

    while True:
        current_time = time.perf_counter()

        absolute_time = current_time - program_start_time
        loop_time = absolute_time % total_duration

        frame = render_frame(
            loop_time=loop_time,
            absolute_time=absolute_time,
            background=background,
            grid_points=grid_points,
            dot_positions=dot_positions
        )

        cv2.imshow(
            WINDOW_NAME,
            frame
        )

        elapsed_since_previous_frame = (
            time.perf_counter()
            - previous_frame_time
        )

        remaining_frame_time = (
            target_frame_interval
            - elapsed_since_previous_frame
        )

        delay_milliseconds = max(
            1,
            int(remaining_frame_time * 1000)
        )

        key = cv2.waitKey(delay_milliseconds) & 0xFF

        previous_frame_time = time.perf_counter()

        if key in (27, ord("q"), ord("Q")):
            break

        if key in (ord("f"), ord("F")):
            fullscreen_enabled = not fullscreen_enabled
            set_fullscreen(fullscreen_enabled)

        if key in (ord("r"), ord("R")):
            program_start_time = time.perf_counter()

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()