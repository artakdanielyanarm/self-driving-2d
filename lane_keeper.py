
import math


class LaneKeeper:

    def __init__(self):

        self.lane_width = 75.0
        self.lookahead = 100.0

        self.target_road = None
        self.target_lane = None
        self.direction = None

        self.lane_error = 0.0
        self.status = "SEARCHING"

    def reset(self):

        self.target_road = None
        self.target_lane = None
        self.direction = None

        self.lane_error = 0.0
        self.status = "SEARCHING"

    def angle_difference(self, target, current):

        return (target - current + 180) % 360 - 180

    def find_lane(self, car, roads):

        candidates = []

        for road in roads.roads:

            x, y, width, height = road

            if not (
                x <= car.x <= x + width
                and y <= car.y <= y + height
            ):
                continue

            vertical = height > width

            if vertical:
                directions = [-90, 90]
                position = car.x
                start = x
                road_width = width
            else:
                directions = [0, 180]
                position = car.y
                start = y
                road_width = height

            direction = min(
                directions,
                key=lambda angle: abs(
                    self.angle_difference(
                        angle, car.heading
                    )
                )
            )

            lane_count = int(
                road_width / self.lane_width
            )

            for index in range(lane_count):

                center = (
                    start
                    + (index + 0.5) * self.lane_width
                )

                distance = abs(position - center)

                heading_error = abs(
                    self.angle_difference(
                        direction, car.heading
                    )
                )

                score = distance + heading_error * 2

                candidates.append({
                    "road": road,
                    "lane": center,
                    "direction": direction,
                    "score": score
                })

        if not candidates:
            return False

        best = min(
            candidates,
            key=lambda item: item["score"]
        )

        self.target_road = best["road"]
        self.target_lane = best["lane"]
        self.direction = best["direction"]

        return True

    def update(self, car, roads):

        if self.target_road is None:

            if not self.find_lane(car, roads):

                self.status = "NO LANE"
                return None

        x, y, width, height = self.target_road

        if height > width:

            self.lane_error = (
                self.target_lane - car.x
            )

            target_x = self.target_lane

            target_y = car.y + (
                math.sin(
                    math.radians(self.direction)
                ) * self.lookahead
            )

        else:

            self.lane_error = (
                self.target_lane - car.y
            )

            target_x = car.x + (
                math.cos(
                    math.radians(self.direction)
                ) * self.lookahead
            )

            target_y = self.target_lane

        target_heading = math.degrees(
            math.atan2(
                target_y - car.y,
                target_x - car.x
            )
        )

        heading_error = self.angle_difference(
            target_heading,
            car.heading
        )

        steering = max(
            -1.0,
            min(1.0, heading_error * 0.03)
        )

        self.status = "LANE FOLLOWING"

        return steering
