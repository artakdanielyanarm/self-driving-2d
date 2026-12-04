
import math


class Camera:
    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.x = 0.0
        self.y = 0.0

        self.zoom = 1.6
        self.angle = 0.0
        self.tilt = 0.65

    def follow(self, target):
        self.x = target.x
        self.y = target.y
        self.angle = math.radians(-90 - target.heading)

    def project(self, x, y, z=0):
        dx = x - self.x
        dy = y - self.y

        rotated_x = (
            dx * math.cos(self.angle)
            - dy * math.sin(self.angle)
        )

        rotated_y = (
            dx * math.sin(self.angle)
            + dy * math.cos(self.angle)
        )

        screen_x = (
            self.width / 2
            + rotated_x * self.zoom
        )

        screen_y = (
            self.height * 0.65
            + rotated_y * self.tilt * self.zoom
            - z * self.zoom
        )

        return int(screen_x), int(screen_y)
