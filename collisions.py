
import math


class CollisionSystem:

    def __init__(self, world):
        self.world = world
        self.car_radius = 33
        self.tree_radius = 10

    def check(self, car):

        # Check trees
        for tree in self.world.trees:

            distance = math.hypot(
                car.x - tree["x"],
                car.y - tree["y"]
            )

            if distance < self.car_radius + self.tree_radius:
                return "TREE"

        # Check buildings
        for building in self.world.buildings:

            half_width = building["width"] / 2
            half_depth = building["depth"] / 2

            left = building["x"] - half_width
            right = building["x"] + half_width

            top = building["y"] - half_depth
            bottom = building["y"] + half_depth

            closest_x = max(left, min(car.x, right))
            closest_y = max(top, min(car.y, bottom))

            distance = math.hypot(
                car.x - closest_x,
                car.y - closest_y
            )

            if distance < self.car_radius:
                return "BUILDING"

        # World boundaries


        # Check dynamic obstacles
        manager = getattr(self.world, "obstacles", None)

        if manager is not None:

            for obj in manager.objects:

                distance = math.hypot(
                    car.x - obj.x,
                    car.y - obj.y
                )

                if distance < self.car_radius + obj.radius:
                    return obj.kind


        if abs(car.x) > 5000 - self.car_radius:
            return "WORLD BOUNDARY"

        if abs(car.y) > 5000 - self.car_radius:
            return "WORLD BOUNDARY"

        return None

    def resolve(self, car, previous_x, previous_y):

        collision = self.check(car)

        if collision:
            car.x = previous_x
            car.y = previous_y
            car.speed = 0.0

        return collision
