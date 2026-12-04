
import math


class RouteBuilder:

    def __init__(self):
        self.lane_offset = 37.5
        self.waypoint_spacing = 20.0
        self.turn_distance = 100.0
        self.curve_steps = 16

    def direction(self, a, b):
        dx = b[0] - a[0]
        dy = b[1] - a[1]

        d = math.hypot(dx, dy)

        return (dx / d, dy / d) if d else (0, 0)

    def lane_position(self, p, d):
        return (
            p[0] - d[1] * self.lane_offset,
            p[1] + d[0] * self.lane_offset
        )

    def build(self, navigation, car=None):

        if not navigation.route:
            return []

        nodes = [
            navigation.nodes[n]
            for n in navigation.route
        ]

        if car is not None:

            a = math.radians(car.heading)

            d = max(
                [(1, 0), (-1, 0), (0, 1), (0, -1)],
                key=lambda v:
                    v[0] * math.cos(a)
                    + v[1] * math.sin(a)
            )

            x, y = nodes[0]

            start = (
                (car.x, y)
                if d[0]
                else (x, car.y)
            )

            if (
                (x - start[0]) * d[0]
                + (y - start[1]) * d[1]
            ) < 150:
                return []

            nodes.insert(0, start)

        if len(nodes) < 2:
            return []

        points = []

        def add(p):
            if not points or math.dist(points[-1], p) > 0.001:
                points.append(p)

        def line(a, b):

            count = max(
                1,
                math.ceil(
                    math.dist(a, b)
                    / self.waypoint_spacing
                )
            )

            for i in range(count + 1):

                t = i / count

                add(tuple(
                    a[j] + (b[j] - a[j]) * t
                    for j in range(2)
                ))

        first = self.direction(nodes[0], nodes[1])

        current = self.lane_position(
            nodes[0], first
        )

        if car is not None:

            if math.dist(
                (car.x, car.y), current
            ) > 25:
                return []

        for i in range(1, len(nodes) - 1):

            c = nodes[i]

            u = self.direction(nodes[i - 1], c)
            v = self.direction(c, nodes[i + 1])

            # Reject unsupported U-turns
            if u[0] * v[0] + u[1] * v[1] < -0.99:
                return []

            p = self.lane_position(c, u)
            q = self.lane_position(c, v)

            # Continue straight
            if u == v:

                line(current, p)
                current = p

                continue

            # Smooth intersection turning
            entry = tuple(
                p[j] - u[j] * self.turn_distance
                for j in range(2)
            )

            end = tuple(
                q[j] + v[j] * self.turn_distance
                for j in range(2)
            )

            control = (
                (q[0], p[1])
                if u[0]
                else (p[0], q[1])
            )

            line(current, entry)

            for k in range(self.curve_steps + 1):

                t = k / self.curve_steps

                add(tuple(
                    (1 - t) ** 2 * entry[j]
                    + 2 * (1 - t) * t * control[j]
                    + t * t * end[j]
                    for j in range(2)
                ))

            current = end

        destination = self.lane_position(
            nodes[-1],
            self.direction(nodes[-2], nodes[-1])
        )

        line(current, destination)

        return points
