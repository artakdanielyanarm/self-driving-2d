
import math


class LaneChangeSystem:

    def __init__(self):

        self.state = "FOLLOWING"

        self.original_lane = None
        self.target_lane = None
        self.obstacle_position = None

        self.lane_width = 75.0
        self.detection_distance = 260.0

        self.front_clearance = 280.0
        self.rear_clearance = 150.0

        self.car_radius = 33.0
        self.safety_margin = 5.0

        self.return_distance = 120.0

    def reset(self):

        self.state = "FOLLOWING"

        self.original_lane = None
        self.target_lane = None
        self.obstacle_position = None

    def coordinates(self, x, y, lane_keeper):

        road = lane_keeper.target_road

        vertical = road[3] > road[2]

        if vertical:

            lateral = x

        else:

            lateral = y

        angle = math.radians(
            lane_keeper.direction
        )

        forward = (
            x * math.cos(angle)
            + y * math.sin(angle)
        )

        return lateral, forward

    def find_blocking_obstacle(
        self,
        car,
        lane_keeper,
        obstacles
    ):

        if lane_keeper.target_road is None:

            return None

        _, car_forward = self.coordinates(
            car.x,
            car.y,
            lane_keeper
        )

        nearest = None

        for x, y, radius, kind in obstacles:

            lateral, forward = self.coordinates(
                x,
                y,
                lane_keeper
            )

            distance = forward - car_forward

            clearance = (
                radius
                + self.car_radius
                + self.safety_margin
            )

            if abs(
                lateral - lane_keeper.target_lane
            ) >= clearance:

                continue

            if not (
                0 < distance <= self.detection_distance
            ):

                continue

            if (
                nearest is None
                or distance < nearest["distance"]
            ):

                nearest = {
                    "x": x,
                    "y": y,
                    "radius": radius,
                    "kind": kind,
                    "distance": distance,
                    "forward": forward
                }

        return nearest

    def lane_is_clear(
        self,
        car,
        lane,
        lane_keeper,
        obstacles,
        returning=False
    ):

        _, car_forward = self.coordinates(
            car.x,
            car.y,
            lane_keeper
        )

        for x, y, radius, kind in obstacles:

            lateral, forward = self.coordinates(
                x,
                y,
                lane_keeper
            )

            distance = forward - car_forward

            clearance = (
                radius
                + self.car_radius
                + self.safety_margin
            )

            if abs(lateral - lane) >= clearance:

                continue

            rear_clearance = self.rear_clearance

            # Earlier return after passing
            # a stationary obstacle
            if returning and kind in (
                "CAR",
                "BARRIER"
            ):

                rear_clearance = 80.0

            if (
                -rear_clearance - radius
                <= distance
                <= self.front_clearance + radius
            ):

                return False

        return True

    def find_alternative_lane(
        self,
        car,
        lane_keeper,
        obstacles
    ):

        road = lane_keeper.target_road

        if road is None:

            return None

        x, y, width, height = road

        if height > width:

            start = x
            end = x + width

        else:

            start = y
            end = y + height

        current = lane_keeper.target_lane

        candidates = [
            current - self.lane_width,
            current + self.lane_width
        ]

        for lane in candidates:

            road_center = (
                start + end
            ) / 2

            # Never enter opposing traffic lanes
            if (
                (lane - road_center)
                * (current - road_center)
                <= 0
            ):

                continue

            if lane < start + self.lane_width / 2:

                continue

            if lane > end - self.lane_width / 2:

                continue

            if self.lane_is_clear(
                car,
                lane,
                lane_keeper,
                obstacles
            ):

                return lane

        return None

    def update(
        self,
        car,
        lane_keeper,
        obstacles
    ):

        if lane_keeper.target_road is None:

            return "NO LANE"

        lateral, forward = self.coordinates(
            car.x,
            car.y,
            lane_keeper
        )

        # STATE 1: FOLLOW ORIGINAL LANE
        if self.state == "FOLLOWING":

            obstacle = self.find_blocking_obstacle(
                car,
                lane_keeper,
                obstacles
            )

            if obstacle is None:

                return "FOLLOWING"

            # Never overtake pedestrians
            if obstacle["kind"] not in (
                "CAR",
                "BARRIER"
            ):

                return "WAITING"

            alternative = self.find_alternative_lane(
                car,
                lane_keeper,
                obstacles
            )

            if alternative is None:

                return "WAITING"

            self.original_lane = (
                lane_keeper.target_lane
            )

            self.target_lane = alternative

            self.obstacle_position = (
                obstacle["forward"]
            )

            lane_keeper.target_lane = alternative

            self.state = "CHANGING"

        # STATE 2: CHANGE LANES
        elif self.state == "CHANGING":

            if not self.lane_is_clear(
                car,
                self.target_lane,
                lane_keeper,
                obstacles
            ):

                return "WAITING"

            if abs(
                lateral - self.target_lane
            ) < 8:

                self.state = "PASSING"

        # STATE 3: PASS OBSTACLE
        elif self.state == "PASSING":

            if not self.lane_is_clear(
                car,
                self.target_lane,
                lane_keeper,
                obstacles
            ):

                return "WAITING"

            passed = (
                forward - self.obstacle_position
                > self.return_distance
            )

            if passed:

                if self.lane_is_clear(
                    car,
                    self.original_lane,
                    lane_keeper,
                    obstacles,
                    returning=True
                ):

                    lane_keeper.target_lane = (
                        self.original_lane
                    )

                    self.state = "RETURNING"

        # STATE 4: RETURN TO ORIGINAL LANE
        elif self.state == "RETURNING":

            if not self.lane_is_clear(
                car,
                self.original_lane,
                lane_keeper,
                obstacles,
                returning=True
            ):

                return "WAITING"

            if abs(
                lateral - self.original_lane
            ) < 8:

                self.reset()

        return self.state
