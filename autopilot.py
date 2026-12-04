
import math

from lane_keeper import LaneKeeper
from lane_change import LaneChangeSystem
from route_builder import RouteBuilder
from route_controller import RouteController


class Autopilot:

    def __init__(self):

        self.mode = "MANUAL"

        self.road_speed = 150.0
        self.offroad_speed = 80.0

        self.target_speed = 0.0
        self.status = "STANDBY"

        self.steering_gain = 0.03

        self.lane_keeper = LaneKeeper()
        self.lane_change = LaneChangeSystem()

        self.gps = RouteController()

        self.gps_requested = False
        self.gps_overtaking = False

    # GPS DESTINATION
    def set_destination(
        self,
        car,
        navigation,
        roads
    ):

        self.gps_requested = True
        self.gps_overtaking = False

        self.lane_keeper.reset()
        self.lane_change.reset()

        points = RouteBuilder().build(
            navigation,
            car
        )

        if not all(
            roads.is_on_road(x, y)
            for x, y in points
        ):

            points = []

        self.gps.set_route(points)

        self.status = self.gps.status

    # CLEAR GPS DESTINATION
    def clear_destination(self):

        self.gps_requested = False
        self.gps_overtaking = False

        self.gps.reset()

        self.lane_keeper.reset()
        self.lane_change.reset()

    # DRIVING MODE SELECTION
    def set_mode(self, mode):

        if mode in (
            "MANUAL",
            "ROAD",
            "OFF-ROAD"
        ):

            if self.gps_overtaking:

                self.gps.reset()

                self.gps.status = (
                    "RESELECT DESTINATION"
                )

            self.gps_overtaking = False

            self.mode = mode

            self.status = "READY"

            self.lane_keeper.reset()
            self.lane_change.reset()

    def cycle_mode(self):

        modes = [
            "MANUAL",
            "ROAD",
            "OFF-ROAD"
        ]

        index = modes.index(
            self.mode
        )

        self.set_mode(
            modes[(index + 1) % 3]
        )

        return self.mode

    # SPEED CONTROLLER
    def speed_control(self, car):

        error = (
            self.target_speed - car.speed
        )

        if error > 10:

            return 1.0

        if error < -10:

            return -1.0

        return 0.0

    # STOP VEHICLE
    def stop(
        self,
        car,
        reason="STOPPING"
    ):

        self.target_speed = 0.0

        self.status = reason

        if car.speed > 0:

            return -1.0, 0.0

        return 0.0, 0.0

    # ROAD BOUNDARY PROTECTION
    def road_ahead_clear(
        self,
        car,
        roads
    ):

        speed = max(
            0.0,
            car.speed
        )

        distance = (
            speed ** 2 / (2 * car.braking)
            + speed * 0.15
            + 80
        )

        angle = math.radians(
            car.heading
        )

        steps = max(
            1,
            math.ceil(distance / 10)
        )

        for i in range(1, steps + 1):

            d = distance * i / steps

            x = (
                car.x
                + math.cos(angle) * d
            )

            y = (
                car.y
                + math.sin(angle) * d
            )

            if abs(x) >= 4960 or abs(y) >= 4960:

                return False

            if not roads.is_on_road(x, y):

                return False

        return True

    # GPS OVERTAKING CONTROLLER
    def update_gps_overtaking(
        self,
        car,
        roads,
        detected_objects
    ):

        state = self.lane_change.update(
            car,
            self.lane_keeper,
            detected_objects
        )

        # Neighboring lane blocked
        if state == "WAITING":

            return self.stop(
                car,
                "GPS WAITING FOR CLEAR LANE"
            )

        # Overtaking completed
        if state == "FOLLOWING":

            self.gps_overtaking = False

            if not self.gps.resume(car):

                return self.stop(
                    car,
                    "GPS REALIGNMENT REQUIRED"
                )

            self.lane_keeper.reset()
            self.lane_change.reset()

            self.status = "GPS RESUMED"

            return 0.0, 0.0

        # Follow temporary overtaking lane
        steering = self.lane_keeper.update(
            car,
            roads
        )

        if steering is None:

            return self.stop(
                car,
                "GPS NO SAFE LANE"
            )

        if not self.road_ahead_clear(
            car,
            roads
        ):

            return self.stop(
                car,
                "GPS ROAD EDGE"
            )

        if state == "CHANGING":

            self.target_speed = 45.0

            self.status = (
                "GPS CHANGING LANE"
            )

        elif state == "PASSING":

            self.target_speed = 65.0

            self.status = (
                "GPS OVERTAKING"
            )

        elif state == "RETURNING":

            self.target_speed = 45.0

            self.status = (
                "GPS RETURNING TO LANE"
            )

        else:

            return self.stop(
                car,
                "GPS WAITING"
            )

        return (
            self.speed_control(car),
            steering
        )

    # GPS DRIVING CONTROLLER
    def update_gps(
        self,
        car,
        roads,
        detected_objects
    ):

        # More responsive GPS lane changes
        self.lane_keeper.lookahead = 40.0

        # Finish existing overtaking maneuver
        if self.gps_overtaking:

            return self.update_gps_overtaking(
                car,
                roads,
                detected_objects
            )

        speed, steering = self.gps.update(
            car
        )

        if speed <= 0:

            return self.stop(
                car,
                self.gps.status
            )

        # Check obstacles on straight GPS segments
        if self.gps.straight_ahead(
            car,
            300
        ):

            self.lane_keeper.reset()

            lane_steering = (
                self.lane_keeper.update(
                    car,
                    roads
                )
            )

            if lane_steering is not None:

                obstacle = (
                    self.lane_change.find_blocking_obstacle(
                        car,
                        self.lane_keeper,
                        detected_objects
                    )
                )

                if obstacle is not None:

                    if obstacle["kind"] in (
                        "CAR",
                        "BARRIER"
                    ):

                        required_distance = max(
                            300.0,
                            obstacle["distance"] + 220.0
                        )

                        if self.gps.straight_ahead(
                            car,
                            required_distance
                        ):

                            state = self.lane_change.update(
                                car,
                                self.lane_keeper,
                                detected_objects
                            )

                            # Temporarily pause GPS
                            if state == "CHANGING":

                                self.gps.pause()

                                self.gps_overtaking = True

                                return self.update_gps_overtaking(
                                    car,
                                    roads,
                                    detected_objects
                                )

                            if state == "WAITING":

                                return self.stop(
                                    car,
                                    "GPS WAITING FOR CLEAR LANE"
                                )

        # Normal GPS navigation
        if not self.road_ahead_clear(
            car,
            roads
        ):

            return self.stop(
                car,
                "GPS ROAD EDGE"
            )

        self.target_speed = speed

        self.status = self.gps.status

        return (
            self.speed_control(car),
            steering
        )

    # MAIN AUTOPILOT CONTROLLER
    def update(
        self,
        car,
        roads,
        avoidance,
        detected_objects,
        predicted_risk,
        manual_throttle,
        manual_steering
    ):

        # MANUAL MODE
        if self.mode == "MANUAL":

            self.status = "DRIVER CONTROL"

            return (
                manual_throttle,
                manual_steering
            )

        # PEDESTRIAN PROTECTION
        if predicted_risk is not None:

            return self.stop(
                car,
                "PEDESTRIAN DANGER"
            )

        # ROAD AUTOPILOT
        if self.mode == "ROAD":

            if not roads.is_on_road(
                car.x,
                car.y
            ):

                return self.stop(
                    car,
                    "OFF ROAD"
                )

            # GPS MODE
            if self.gps_requested:

                return self.update_gps(
                    car,
                    roads,
                    detected_objects
                )

            # NORMAL LANE KEEPING
            # Preserve original lookahead
            self.lane_keeper.lookahead = 100.0

            steering = self.lane_keeper.update(
                car,
                roads
            )

            if steering is None:

                return self.stop(
                    car,
                    "NO LANE"
                )

            if not self.road_ahead_clear(
                car,
                roads
            ):

                return self.stop(
                    car,
                    "ROAD END"
                )

            # AUTOMATIC OVERTAKING
            state = self.lane_change.update(
                car,
                self.lane_keeper,
                detected_objects
            )

            if state == "WAITING":

                return self.stop(
                    car,
                    "WAITING FOR CLEAR LANE"
                )

            steering = self.lane_keeper.update(
                car,
                roads
            )

            if steering is None:

                return self.stop(
                    car,
                    "NO LANE"
                )

            if state == "CHANGING":

                self.target_speed = 70.0

                self.status = "CHANGING LANE"

            elif state == "PASSING":

                self.target_speed = 90.0

                self.status = "OVERTAKING"

            elif state == "RETURNING":

                self.target_speed = 70.0

                self.status = "RETURNING TO LANE"

            else:

                self.target_speed = self.road_speed

                self.status = "LANE FOLLOWING"

            if abs(steering) > 0.3:

                self.target_speed = min(
                    self.target_speed,
                    70.0
                )

            return (
                self.speed_control(car),
                steering
            )

        # OFF-ROAD AUTOPILOT
        if self.mode == "OFF-ROAD":

            self.target_speed = self.offroad_speed

            path = avoidance.choose_path(
                car,
                detected_objects
            )

            if path is None:

                return self.stop(
                    car,
                    "PATH BLOCKED"
                )

            angle = math.radians(
                car.heading + path["angle"]
            )

            x = (
                car.x
                + math.cos(angle)
                * avoidance.lookahead
            )

            y = (
                car.y
                + math.sin(angle)
                * avoidance.lookahead
            )

            if abs(x) >= 4960 or abs(y) >= 4960:

                return self.stop(
                    car,
                    "WORLD BOUNDARY"
                )

            steering = max(
                -1.0,
                min(
                    1.0,
                    path["angle"] * self.steering_gain
                )
            )

            if abs(path["angle"]) >= 15:

                self.target_speed *= 0.5

                self.status = "AVOIDING OBSTACLE"

            else:

                self.status = "DRIVING OFF-ROAD"

            return (
                self.speed_control(car),
                steering
            )

        return self.stop(car)
