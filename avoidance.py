
import math


class AvoidanceSystem:

    def __init__(self):

        self.enabled = False
        self.active = False

        self.direction = "NONE"
        self.lookahead = 280

        self.clearance = 48

        self.candidate_angles = [
            0, -15, 15, -30, 30, -45, 45
        ]

    def path_clearance(
        self, car, obstacles, offset
    ):

        angle = math.radians(
            car.heading + offset
        )

        nearest = self.lookahead

        for x, y, radius, kind in obstacles:

            dx = x - car.x
            dy = y - car.y

            forward = (
                dx * math.cos(angle)
                + dy * math.sin(angle)
            )

            lateral = abs(
                -dx * math.sin(angle)
                + dy * math.cos(angle)
            )

            safe_radius = (
                radius + self.clearance
            )

            if lateral >= safe_radius:
                continue

            half_chord = math.sqrt(
                safe_radius ** 2 - lateral ** 2
            )

            if forward + half_chord < 0:
                continue

            distance = max(
                0, forward - half_chord
            )

            nearest = min(nearest, distance)

        return nearest

    def evaluate(self, car, obstacles):

        candidates = []

        for offset in self.candidate_angles:

            clearance = self.path_clearance(
                car,
                obstacles,
                offset
            )

            score = (
                clearance - abs(offset) * 1.5
            )

            candidates.append({
                "angle": offset,
                "clearance": clearance,
                "score": score
            })

        return candidates

    def choose_path(self, car, obstacles):

        candidates = self.evaluate(
            car, obstacles
        )

        safe_paths = [
            path for path in candidates
            if path["clearance"] >= self.lookahead
        ]

        if not safe_paths:

            self.direction = "STOP"
            return None

        best = max(
            safe_paths,
            key=lambda path: path["score"]
        )

        if best["angle"] < 0:
            self.direction = "LEFT"

        elif best["angle"] > 0:
            self.direction = "RIGHT"

        else:
            self.direction = "STRAIGHT"

        return best


    def draw(self, screen, camera, car, obstacles):

        import pygame

        candidates = self.evaluate(car, obstacles)
        best = self.choose_path(car, obstacles)

        start = camera.project(car.x, car.y)

        for path in candidates:

            angle = math.radians(
                car.heading + path["angle"]
            )

            distance = self.lookahead

            x = car.x + math.cos(angle) * distance
            y = car.y + math.sin(angle) * distance

            end = camera.project(x, y)

            if path["clearance"] >= self.lookahead:
                color = (70, 220, 120)
            else:
                color = (255, 70, 70)

            pygame.draw.line(
                screen, color, start, end, 2
            )

        if best is not None:

            angle = math.radians(
                car.heading + best["angle"]
            )

            x = car.x + math.cos(angle) * self.lookahead
            y = car.y + math.sin(angle) * self.lookahead

            end = camera.project(x, y)

            pygame.draw.line(
                screen,
                (70, 220, 255),
                start,
                end,
                4
            )

            pygame.draw.circle(
                screen,
                (70, 220, 255),
                end,
                7
            )
