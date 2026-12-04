
import math


class SafetySystem:

    def __init__(self):
        self.enabled = True

        self.safety_margin = 25.0
        self.reaction_time = 0.15

        self.active = False
        self.reason = ""
        self.required_distance = 0.0

        self.brake_locked = False

    def braking_distance(self, car):

        speed = max(0.0, car.speed)

        return (
            speed ** 2 / (2 * car.braking)
            + speed * self.reaction_time
            + self.safety_margin
        )

    def update(self, car, readings, throttle):

        self.active = False
        self.reason = ""

        self.required_distance = self.braking_distance(car)

        if not self.enabled:
            self.brake_locked = False
            return throttle

        # Allow reversing away from danger.
        if car.speed < 0 or (
            car.speed <= 0 and throttle < 0
        ):
            self.brake_locked = False
            return throttle

        obstacles = [
            reading
            for reading in readings.values()
            if reading is not None
        ]

        if not obstacles:
            self.brake_locked = False
            return throttle

        nearest = min(
            obstacles,
            key=lambda item: item["distance"]
        )

        distance = nearest["distance"]

        # Activate emergency braking.
        if distance <= self.required_distance:
            self.brake_locked = True

        # Keep braking until the vehicle stops.
        if self.brake_locked:

            if car.speed > 0:
                self.active = True
                self.reason = (
                    f"OBSTACLE: {nearest['type']}"
                )
                return -1

            # Prevent repeated acceleration near danger.
            if distance <= self.safety_margin + 15:
                self.active = True
                self.reason = (
                    f"OBSTACLE: {nearest['type']}"
                )
                return min(0, throttle)

            self.brake_locked = False

        return throttle

    def prevent_unwanted_reverse(self, car):

        if self.active and car.speed < 0:
            car.speed = 0.0
