
import math


class RouteController:

    def __init__(self):

        self.reset()

    def reset(self):

        self.waypoints = []
        self.current_index = 0

        self.active = False
        self.arrived = False
        self.paused = False

        self.status = "STANDBY"

    def set_route(self, waypoints):

        self.reset()

        self.waypoints = list(waypoints)

        self.active = len(self.waypoints) > 1

        self.status = (
            "ROUTE ACTIVE"
            if self.active
            else "NO VALID ROUTE"
        )

        return self.active

    def pause(self):

        if self.active:

            self.paused = True
            self.status = "GPS OVERTAKING"

    def resume(self, car):

        if not self.active:
            return False

        position = (car.x, car.y)

        # Search nearby forward waypoints
        start = self.current_index

        end = min(
            len(self.waypoints),
            start + 50
        )

        nearest = min(
            range(start, end),
            key=lambda i: math.dist(
                position,
                self.waypoints[i]
            )
        )

        distance = math.dist(
            position,
            self.waypoints[nearest]
        )

        if distance > 45:

            self.status = "GPS REALIGNMENT REQUIRED"

            return False

        self.current_index = nearest

        self.paused = False

        self.status = "GPS RESUMED"

        return True

    def progress(self):

        if self.arrived:
            return 100.0

        return (
            100 * self.current_index
            / max(1, len(self.waypoints) - 1)
        )

    def straight_ahead(self, car, distance=450):

        if not self.active:
            return False

        points = self.waypoints

        index = self.current_index

        if index >= len(points) - 1:
            return False

        heading = math.radians(car.heading)

        forward_x = math.cos(heading)
        forward_y = math.sin(heading)

        travelled = 0.0

        for i in range(index, len(points) - 1):

            x1, y1 = points[i]
            x2, y2 = points[i + 1]

            dx = x2 - x1
            dy = y2 - y1

            length = math.hypot(dx, dy)

            if length < 0.001:
                continue

            dot = (
                dx * forward_x
                + dy * forward_y
            ) / length

            # Do not overtake near GPS turns
            if dot < 0.985:
                return False

            travelled += length

            if travelled >= distance:
                return True

        return False

    def update(self, car):

        if not self.active:
            return 0.0, 0.0

        if self.paused:
            return 0.0, 0.0

        position = (car.x, car.y)

        last = len(self.waypoints) - 1

        # Advance through waypoints
        while self.current_index < last:

            i = self.current_index

            current_distance = math.dist(
                position,
                self.waypoints[i]
            )

            next_distance = math.dist(
                position,
                self.waypoints[i + 1]
            )

            if next_distance < current_distance:

                self.current_index += 1

            else:
                break

        remaining = math.dist(
            position,
            self.waypoints[-1]
        )

        # Destination reached
        if (
            self.current_index >= last - 2
            and remaining <= 22
        ):

            self.active = False
            self.arrived = True

            self.current_index = last

            self.status = "DESTINATION REACHED"

            return 0.0, 0.0

        # GPS lookahead
        target = self.current_index

        while (
            target < last
            and math.dist(
                position,
                self.waypoints[target]
            ) < 45
        ):

            target += 1

        x, y = self.waypoints[target]

        target_heading = math.degrees(
            math.atan2(
                y - car.y,
                x - car.x
            )
        )

        error = (
            target_heading
            - car.heading
            + 180
        ) % 360 - 180

        # Route deviation protection
        if (
            abs(error) > 85
            or math.dist(
                position,
                self.waypoints[self.current_index]
            ) > 85
        ):

            self.status = "GPS REALIGNMENT REQUIRED"

            return 0.0, 0.0

        # GPS driving speed
        speed = (
            65.0
            if abs(error) < 10
            else 35.0
        )

        # Destination braking
        if target == last:

            speed = min(
                speed,
                max(
                    12.0,
                    math.sqrt(
                        2 * car.braking
                        * max(0, remaining - 22)
                    )
                )
            )

        self.status = (
            "GPS FOLLOWING"
            if abs(error) < 10
            else "GPS TURNING"
        )

        steering = max(
            -1.0,
            min(1.0, error * 0.03)
        )

        return speed, steering
