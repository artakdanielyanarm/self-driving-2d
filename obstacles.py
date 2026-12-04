
import math
import random
import pygame


class Obstacle:
    def __init__(
        self, x, y, radius, kind,
        speed=0, heading=0
    ):
        self.x = x
        self.y = y
        self.radius = radius
        self.kind = kind
        self.speed = speed
        self.heading = heading

        self.start_x = x
        self.start_y = y
        self.travel_limit = 400

    def update(self, dt):

        if self.speed == 0:
            return

        angle = math.radians(self.heading)

        self.x += math.cos(angle) * self.speed * dt
        self.y += math.sin(angle) * self.speed * dt

        distance = math.hypot(
            self.x - self.start_x,
            self.y - self.start_y
        )

        if distance >= self.travel_limit:
            self.heading = (self.heading + 180) % 360

            self.start_x = self.x
            self.start_y = self.y


class ObstacleManager:

    def __init__(self):
        self.objects = []
        self.generate()

    def generate(self):

        self.objects.clear()

        # Stationary vehicle
        self.objects.append(
            Obstacle(37.5, -650, 32, "CAR")
        )

        # Road barrier
        self.objects.append(
            Obstacle(-37.5, -1400, 22, "BARRIER")
        )

        # Walking pedestrian
        self.objects.append(
            Obstacle(-200, -400, 8, "PEDESTRIAN", 45, 0)
        )

        # Running pedestrian
        self.objects.append(
            Obstacle(200, -900, 8, "PEDESTRIAN", 110, 180)
        )

        # Random rocks in off-road areas
        rng = random.Random(25)

        for _ in range(40):

            x = rng.choice([-1, 1]) * rng.randint(200, 800)
            y = rng.randint(-4000, 4000)

            if abs(y + 1000) < 180:
                continue

            if abs(y - 1000) < 180:
                continue

            self.objects.append(
                Obstacle(x, y, 15, "ROCK")
            )

    def update(self, dt):

        for obstacle in self.objects:
            obstacle.update(dt)

    def draw_obstacle(self, screen, camera, obj):

        x, y = camera.project(obj.x, obj.y)

        radius = max(
            3, int(obj.radius * camera.zoom)
        )

        if obj.kind == "PEDESTRIAN":

            head = camera.project(
                obj.x, obj.y, 20
            )

            body = camera.project(
                obj.x, obj.y, 10
            )

            pygame.draw.line(
                screen,
                (35, 45, 65),
                (x, y),
                body,
                5
            )

            pygame.draw.line(
                screen,
                (210, 80, 60),
                body,
                head,
                7
            )

            pygame.draw.circle(
                screen,
                (225, 185, 150),
                head,
                5
            )

        elif obj.kind == "CAR":

            points = [
                camera.project(obj.x - 17, obj.y - 28, 15),
                camera.project(obj.x + 17, obj.y - 28, 15),
                camera.project(obj.x + 17, obj.y + 28, 15),
                camera.project(obj.x - 17, obj.y + 28, 15)
            ]

            pygame.draw.polygon(
                screen,
                (160, 45, 45),
                points
            )

        elif obj.kind == "BARRIER":

            pygame.draw.circle(
                screen,
                (240, 145, 30),
                (x, y),
                radius
            )

        elif obj.kind == "ROCK":

            pygame.draw.circle(
                screen,
                (105, 105, 100),
                (x, y),
                radius
            )

    def draw(self, screen, camera, car):

        for obj in self.objects:

            distance = math.hypot(
                obj.x - car.x,
                obj.y - car.y
            )

            if distance < 1000:
                self.draw_obstacle(
                    screen, camera, obj
                )
