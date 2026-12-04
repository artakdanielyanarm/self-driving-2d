
import math


class PredictionSystem:

    def __init__(self):

        self.horizon = 3.0
        self.time_step = 0.1

        self.detection_range = 400.0

        self.car_radius = 33.0
        self.safety_margin = 15.0

    def predict(
        self, car, manager,
        paused=False
    ):

        speed = max(0.0, car.speed)

        if speed == 0:
            return None

        angle = math.radians(car.heading)

        car_vx = math.cos(angle) * speed
        car_vy = math.sin(angle) * speed

        earliest = None

        for obj in manager.objects:

            if obj.kind != "PEDESTRIAN":
                continue

            distance = math.hypot(
                obj.x - car.x,
                obj.y - car.y
            )

            if distance > self.detection_range:
                continue

            obj_angle = math.radians(obj.heading)

            obj_speed = 0.0 if paused else obj.speed

            obj_vx = math.cos(obj_angle) * obj_speed
            obj_vy = math.sin(obj_angle) * obj_speed

            safe_radius = (
                self.car_radius
                + obj.radius
                + self.safety_margin
            )

            steps = int(
                self.horizon / self.time_step
            )

            for step in range(steps + 1):

                t = step * self.time_step

                # Future vehicle position
                car_x = car.x + car_vx * t
                car_y = car.y + car_vy * t

                # Future pedestrian position
                obj_x = obj.x + obj_vx * t
                obj_y = obj.y + obj_vy * t

                separation = math.hypot(
                    car_x - obj_x,
                    car_y - obj_y
                )

                if separation <= safe_radius:

                    if (
                        earliest is None
                        or t < earliest["time"]
                    ):

                        earliest = {
                            "type": obj.kind,
                            "time": t,
                            "distance": speed * t,
                            "x": obj_x,
                            "y": obj_y
                        }

                    break

        return earliest
