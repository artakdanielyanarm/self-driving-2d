
import pygame


class RoadNetwork:
    def __init__(self):
        self.road_color = (55, 58, 63)
        self.line_color = (235, 235, 220)

        self.roads = [
            (-150, -5000, 300, 10000),
            (-5000, -1150, 10000, 300),
            (-5000, 850, 10000, 300),
            (-1150, -5000, 300, 10000),
            (850, -5000, 300, 10000)
        ]

    def is_on_road(self, x, y):
        for rx, ry, width, height in self.roads:
            if rx <= x <= rx + width:
                if ry <= y <= ry + height:
                    return True

        return False

    def draw(self, screen, camera):

        # Draw asphalt
        for x, y, width, height in self.roads:

            points = [
                camera.project(x, y),
                camera.project(x + width, y),
                camera.project(x + width, y + height),
                camera.project(x, y + height)
            ]

            pygame.draw.polygon(
                screen,
                self.road_color,
                points
            )

        # Draw lane markings
        for x, y, width, height in self.roads:

            if height > width:
                for offset in [75, 150, 225]:
                    for pos in range(y, y + height, 80):

                        if self.in_intersection(x + offset, pos + 20):
                            continue

                        pygame.draw.line(
                            screen,
                            self.line_color,
                            camera.project(x + offset, pos),
                            camera.project(x + offset, pos + 40),
                            3
                        )

            else:
                for offset in [75, 150, 225]:
                    for pos in range(x, x + width, 80):

                        if self.in_intersection(pos + 20, y + offset):
                            continue

                        pygame.draw.line(
                            screen,
                            self.line_color,
                            camera.project(pos, y + offset),
                            camera.project(pos + 40, y + offset),
                            3
                        )

    def in_intersection(self, x, y):
        count = 0

        for rx, ry, width, height in self.roads:
            if rx <= x <= rx + width:
                if ry <= y <= ry + height:
                    count += 1

        return count > 1
