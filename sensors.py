
import math
import pygame


class SensorSystem:

    def __init__(self):
        self.long_range = 200
        self.long_fov = 40

        self.short_range = 70
        self.short_fov = 120

    def origin(self, car):
        angle = math.radians(car.heading)

        return (
            car.x + math.cos(angle) * 30,
            car.y + math.sin(angle) * 30
        )

    def get_obstacles(self, world):
        obstacles = []

        for tree in world.trees:
            obstacles.append((
                tree["x"],
                tree["y"],
                10,
                "TREE"
            ))

        for building in world.buildings:
            radius = math.hypot(
                building["width"] / 2,
                building["depth"] / 2
            )

            obstacles.append((
                building["x"],
                building["y"],
                radius,
                "BUILDING"
            ))

        
        # Detect dynamic obstacles
        manager = getattr(world, "obstacles", None)

        if manager is not None:
            for obj in manager.objects:
                obstacles.append((
                    obj.x,
                    obj.y,
                    obj.radius,
                    obj.kind
                ))

        return obstacles


    def scan(self, car, obstacles, distance_limit, fov):

        origin_x, origin_y = self.origin(car)

        nearest = None

        for x, y, radius, kind in obstacles:

            dx = x - origin_x
            dy = y - origin_y

            center_distance = math.hypot(dx, dy)

            distance = max(0, center_distance - radius)

            if distance > distance_limit:
                continue

            angle = math.degrees(math.atan2(dy, dx))

            difference = (
                angle - car.heading + 180
            ) % 360 - 180

            if center_distance <= radius:
                angular_radius = 180
            else:
                angular_radius = math.degrees(
                    math.asin(radius / center_distance)
                )

            if abs(difference) > fov / 2 + angular_radius:
                continue

            if nearest is None or distance < nearest["distance"]:
                nearest = {
                    "type": kind,
                    "distance": distance,
                    "angle": difference,
                    "x": x,
                    "y": y
                }

        return nearest

    def read(self, car, world):

        obstacles = self.get_obstacles(world)

        return {
            "long": self.scan(
                car,
                obstacles,
                self.long_range,
                self.long_fov
            ),

            "short": self.scan(
                car,
                obstacles,
                self.short_range,
                self.short_fov
            )
        }

    def draw_cone(
        self, screen, camera, car,
        distance, fov, color, detected
    ):

        origin_x, origin_y = self.origin(car)

        points = [
            camera.project(origin_x, origin_y)
        ]

        for i in range(31):

            angle = math.radians(
                car.heading - fov / 2
                + fov * i / 30
            )

            x = origin_x + math.cos(angle) * distance
            y = origin_y + math.sin(angle) * distance

            points.append(camera.project(x, y))

        overlay = pygame.Surface(
            screen.get_size(),
            pygame.SRCALPHA
        )

        if detected:
            color = (255, 65, 65)

        pygame.draw.polygon(
            overlay,
            (*color, 45),
            points
        )

        pygame.draw.lines(
            overlay,
            (*color, 210),
            True,
            points,
            2
        )

        screen.blit(overlay, (0, 0))

    def draw(self, screen, camera, car, readings):

        self.draw_cone(
            screen,
            camera,
            car,
            self.long_range,
            self.long_fov,
            (40, 150, 255),
            readings["long"] is not None
        )

        self.draw_cone(
            screen,
            camera,
            car,
            self.short_range,
            self.short_fov,
            (255, 180, 40),
            readings["short"] is not None
        )
