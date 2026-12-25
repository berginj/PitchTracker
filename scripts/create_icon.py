#!/usr/bin/env python
"""Generate application icon for PitchTracker with existing OpenCV dependency."""

import os
import struct

import cv2
import numpy as np


def create_icon():
    """Create a simple but professional icon for PitchTracker."""

    # Create directory
    os.makedirs("assets", exist_ok=True)

    # Create a 256x256 base image
    size = 256
    img = np.zeros((size, size, 4), dtype=np.uint8)

    # Color scheme - Blue matching launcher UI
    bg_color = (243, 150, 33, 255)
    accent_color = (255, 255, 255, 255)

    # Draw rounded rectangle background
    margin = 20
    radius = 30
    cv2.rectangle(img, (margin + radius, margin), (size - margin - radius, size - margin), bg_color, -1)
    cv2.rectangle(img, (margin, margin + radius), (size - margin, size - margin - radius), bg_color, -1)
    for x, y in ((margin + radius, margin + radius), (size - margin - radius, margin + radius),
                 (margin + radius, size - margin - radius), (size - margin - radius, size - margin - radius)):
        cv2.circle(img, (x, y), radius, bg_color, -1, cv2.LINE_AA)

    # Draw baseball/tracking elements
    # Draw a baseball trajectory arc
    center_x = size // 2
    center_y = size // 2

    # Baseball at the end of trajectory
    ball_radius = 25
    ball_x = center_x + 60
    ball_y = center_y - 40
    cv2.circle(img, (ball_x, ball_y), ball_radius, accent_color, -1, cv2.LINE_AA)

    # Stitching on baseball
    stitch_color = (200, 200, 200, 255)
    cv2.ellipse(img, (ball_x, ball_y), (ball_radius - 5, ball_radius - 5), 0, -45, 135,
                stitch_color, 3, cv2.LINE_AA)
    cv2.ellipse(img, (ball_x, ball_y), (ball_radius - 5, ball_radius - 5), 0, 135, 315,
                stitch_color, 3, cv2.LINE_AA)

    # Draw trajectory path (dotted line)
    path_points = []
    for i in range(8):
        t = i / 7.0
        point_x = margin + 40 + t * (ball_x - margin - 40)
        # Quadratic curve for trajectory
        point_y = size - margin - 40 - t * 60 + (t * t) * 80
        path_points.append((round(point_x), round(point_y)))

    # Draw dots along trajectory
    for point in path_points:
        dot_size = 5
        cv2.circle(img, point, dot_size, accent_color, -1, cv2.LINE_AA)

    # Draw "PT" text at bottom
    text = "PT"
    text_width = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 2, 3)[0][0]
    text_x = (size - text_width) // 2 - 10
    text_y = size - margin - 20
    cv2.putText(img, text, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 2, accent_color, 3, cv2.LINE_AA)

    # Save as ICO with multiple sizes
    icon_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    images = []

    for icon_size in icon_sizes:
        resized = cv2.resize(img, icon_size, interpolation=cv2.INTER_AREA)
        success, encoded = cv2.imencode(".png", resized)
        if not success:
            raise RuntimeError(f"Could not encode icon size {icon_size}")
        images.append(encoded.tobytes())

    # Save as .ico
    ico_path = "assets/icon.ico"
    offset = 6 + 16 * len(images)
    with open(ico_path, "wb") as icon:
        icon.write(struct.pack("<HHH", 0, 1, len(images)))
        for (width, height), data in zip(icon_sizes, images):
            icon.write(struct.pack("<BBBBHHII", width % 256, height % 256, 0, 0, 1, 32, len(data), offset))
            offset += len(data)
        for data in images:
            icon.write(data)

    print(f"Created icon: {ico_path}")
    print(f"  Sizes: {', '.join(f'{s[0]}x{s[1]}' for s in icon_sizes)}")

    # Also save as PNG for preview
    png_path = "assets/icon.png"
    if not cv2.imwrite(png_path, img):
        raise RuntimeError("Could not save the icon preview")
    print(f"Created preview: {png_path}")

    return ico_path


if __name__ == "__main__":
    create_icon()
