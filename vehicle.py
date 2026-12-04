
import math


class Vehicle:
    def __init__(self, x=0, y=0):
        self.x = x
        self.y = y
        self.heading = -90.0

        self.speed = 0.0
        self.max_speed = 300.0
        self.max_reverse_speed = 90.0

        self.acceleration = 120.0
        self.braking = 240.0
        self.friction = 45.0
        self.turn_speed = 100.0

    def update(self, throttle, steering, dt):

        # Acceleration and braking
        if throttle > 0:
            rate = self.braking if self.speed < 0 else self.acceleration
            self.speed += rate * dt

        elif throttle < 0:
            rate = self.braking if self.speed > 0 else self.acceleration
            self.speed -= rate * dt

        else:
            if self.speed > 0:
                self.speed = max(
                    0, self.speed - self.friction * dt
                )
            elif self.speed < 0:
                self.speed = min(
                    0, self.speed + self.friction * dt
                )

        # Speed limits
        self.speed = max(
            -self.max_reverse_speed,
            min(self.speed, self.max_speed)
        )

        # Steering depends on movement
        if abs(self.speed) > 1:
            steering_factor = min(abs(self.speed) / 80, 1)
            direction = 1 if self.speed > 0 else -1

            self.heading += (
                steering
                * self.turn_speed
                * steering_factor
                * direction
                * dt
            )

        self.heading %= 360

        # Update world position
        radians = math.radians(self.heading)

        self.x += math.cos(radians) * self.speed * dt
        self.y += math.sin(radians) * self.speed * dt
