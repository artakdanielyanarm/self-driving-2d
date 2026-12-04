
import math
import pygame


def draw_vehicle(screen, camera, car):

    angle = math.radians(car.heading + 90)

    def project(x, y, z=0):
        rx = x * math.cos(angle) - y * math.sin(angle)
        ry = x * math.sin(angle) + y * math.cos(angle)

        return camera.project(
            car.x + rx,
            car.y + ry,
            z
        )

    def face(points, color):
        projected = [
            project(x, y, z)
            for x, y, z in points
        ]
        pygame.draw.polygon(screen, color, projected)

    # Shadow
    face([
        (-19, -32, 0),
        (19, -32, 0),
        (19, 32, 0),
        (-19, 32, 0)
    ], (35, 37, 40))

    # Wheels
    for x in [-19, 19]:
        for y in [-19, 19]:
            face([
                (x - 4, y - 8, 0),
                (x + 4, y - 8, 0),
                (x + 4, y + 8, 0),
                (x - 4, y + 8, 0)
            ], (10, 10, 10))

    # Rear panel
    face([
        (-17, 30, 5),
        (17, 30, 5),
        (17, 30, 19),
        (-17, 30, 19)
    ], (18, 18, 20))

    # Upper body
    face([
        (-17, -30, 19),
        (17, -30, 19),
        (17, 30, 19),
        (-17, 30, 19)
    ], (38, 40, 44))

    # Left window
    face([
        (-17, -19, 19),
        (-17, 22, 19),
        (-13, 18, 32),
        (-13, -7, 32)
    ], (55, 75, 90))

    # Right window
    face([
        (17, -19, 19),
        (17, 22, 19),
        (13, 18, 32),
        (13, -7, 32)
    ], (55, 75, 90))

    # Windshield
    face([
        (-17, -19, 19),
        (17, -19, 19),
        (13, -7, 32),
        (-13, -7, 32)
    ], (85, 110, 125))

    # Rear window
    face([
        (-17, 22, 19),
        (17, 22, 19),
        (13, 18, 32),
        (-13, 18, 32)
    ], (48, 68, 80))

    # Roof
    face([
        (-13, -7, 32),
        (13, -7, 32),
        (13, 18, 32),
        (-13, 18, 32)
    ], (22, 24, 27))

    # Headlights
    for x in [-11, 11]:
        pygame.draw.circle(
            screen,
            (245, 245, 220),
            project(x, -28, 19),
            4
        )

    # Rear lights
    for x in [-12, 12]:
        pygame.draw.circle(
            screen,
            (210, 25, 25),
            project(x, 30, 14),
            4
        )
