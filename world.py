
import pygame
import random
import math


class World:
    def __init__(self, roads):
        self.roads = roads
        self.trees = []
        self.buildings = []

        self.generate()

    def generate(self):
        rng = random.Random(42)

        # Generate trees
        for _ in range(3500):
            x = rng.randint(-4800, 4800)
            y = rng.randint(-4800, 4800)

            if not self.roads.is_on_road(x, y):
                self.trees.append({
                    "x": x,
                    "y": y,
                    "height": rng.randint(35, 65)
                })

        # Generate buildings
        for cx, cy in [
            (500, -500),
            (-500, -500),
            (500, 500),
            (-500, 500)
        ]:
            for dx in range(-200, 201, 120):
                for dy in range(-200, 201, 120):

                    x = cx + dx
                    y = cy + dy

                    self.buildings.append({
                        "x": x,
                        "y": y,
                        "width": 65,
                        "depth": 65,
                        "height": rng.randint(30, 90)
                    })

        # Remove trees near buildings
        self.trees = [
            tree for tree in self.trees
            if not any(
                abs(tree["x"] - b["x"]) < 65
                and abs(tree["y"] - b["y"]) < 65
                for b in self.buildings
            )
        ]

    def draw_tree(self, screen, camera, tree):
        x = tree["x"]
        y = tree["y"]
        h = tree["height"]

        base = camera.project(x, y)
        top = camera.project(x, y, h)

        pygame.draw.line(
            screen,
            (95, 65, 40),
            base,
            top,
            max(2, int(6 * camera.zoom))
        )

        radius = int(h * 0.35 * camera.zoom)

        pygame.draw.circle(
            screen,
            (30, 85, 40),
            top,
            radius
        )

        pygame.draw.circle(
            screen,
            (55, 120, 55),
            (top[0] - radius // 4,
             top[1] - radius // 4),
            int(radius * 0.7)
        )

    def draw_building(self, screen, camera, b):
        x = b["x"]
        y = b["y"]
        w = b["width"] / 2
        d = b["depth"] / 2
        h = b["height"]

        corners = [
            (x - w, y - d),
            (x + w, y - d),
            (x + w, y + d),
            (x - w, y + d)
        ]

        ground = [
            camera.project(px, py)
            for px, py in corners
        ]

        roof = [
            camera.project(px, py, h)
            for px, py in corners
        ]

        walls = []

        for i in range(4):
            j = (i + 1) % 4

            depth = (
                ground[i][1] + ground[j][1]
            ) / 2

            walls.append((
                depth,
                [
                    ground[i],
                    ground[j],
                    roof[j],
                    roof[i]
                ],
                (160, 150, 135)
                if i % 2 == 0
                else (115, 110, 105)
            ))

        for _, points, color in sorted(
            walls, key=lambda wall: wall[0]
        ):
            pygame.draw.polygon(
                screen, color, points
            )

        pygame.draw.polygon(
            screen,
            (95, 65, 55),
            roof
        )

        pygame.draw.polygon(
            screen,
            (65, 50, 45),
            roof,
            2
        )

    def draw(self, screen, camera, car):
        objects = []

        # Nearby trees
        for tree in self.trees:
            distance = math.hypot(
                tree["x"] - car.x,
                tree["y"] - car.y
            )

            if distance < 1000:
                depth = camera.project(
                    tree["x"], tree["y"]
                )[1]

                objects.append(
                    (depth, "tree", tree)
                )

        # Nearby buildings
        for building in self.buildings:
            distance = math.hypot(
                building["x"] - car.x,
                building["y"] - car.y
            )

            if distance < 1000:
                depth = camera.project(
                    building["x"], building["y"]
                )[1]

                objects.append(
                    (depth, "building", building)
                )

        # Include the vehicle in depth sorting
        objects.append((
            camera.project(car.x, car.y)[1],
            "vehicle",
            car
        ))

        from vehicle_renderer import draw_vehicle

        # Draw distant objects first
        objects.sort(key=lambda item: item[0])

        for _, kind, obj in objects:
            if kind == "tree":
                self.draw_tree(screen, camera, obj)

            elif kind == "building":
                self.draw_building(screen, camera, obj)

            elif kind == "vehicle":
                draw_vehicle(screen, camera, obj)
