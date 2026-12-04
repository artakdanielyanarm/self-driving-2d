
import math
import heapq
import pygame


class NavigationSystem:

    def __init__(self):

        self.nodes = {}
        self.graph = {}

        self.route = []
        self.destination = None

        self.status = "NO DESTINATION"

    # Build the navigation map
    def build_map(self, roads):

        self.nodes.clear()
        self.graph.clear()

        vertical_roads = []
        horizontal_roads = []

        for road in roads.roads:

            x, y, width, height = road

            if height > width:
                vertical_roads.append(road)
            else:
                horizontal_roads.append(road)

        # Discover intersections
        for vertical in vertical_roads:

            vx, vy, vw, vh = vertical

            for horizontal in horizontal_roads:

                hx, hy, hw, hh = horizontal

                center_x = vx + vw / 2
                center_y = hy + hh / 2

                if not (
                    hx <= center_x <= hx + hw
                    and vy <= center_y <= vy + vh
                ):
                    continue

                node_id = len(self.nodes)

                self.nodes[node_id] = (
                    center_x,
                    center_y
                )

                self.graph[node_id] = []

        # Connect neighboring intersections
        for node_id, position in self.nodes.items():

            x, y = position

            neighbors = {}

            for other_id, other_position in self.nodes.items():

                if node_id == other_id:
                    continue

                ox, oy = other_position

                dx = ox - x
                dy = oy - y

                direction = None

                if abs(dx) < 0.01:

                    direction = (
                        "SOUTH" if dy > 0 else "NORTH"
                    )

                elif abs(dy) < 0.01:

                    direction = (
                        "EAST" if dx > 0 else "WEST"
                    )

                if direction is None:
                    continue

                distance = math.hypot(dx, dy)

                if (
                    direction not in neighbors
                    or distance < neighbors[direction][1]
                ):

                    neighbors[direction] = (
                        other_id,
                        distance
                    )

            self.graph[node_id] = list(
                neighbors.values()
            )

        self.status = "MAP READY"

    # Find the nearest intersection
    def nearest_node(self, x, y):

        if not self.nodes:
            return None

        return min(
            self.nodes,
            key=lambda node_id: math.hypot(
                self.nodes[node_id][0] - x,
                self.nodes[node_id][1] - y
            )
        )

    # Dijkstra shortest-path algorithm
    def shortest_path(self, start, destination):

        if start not in self.graph:
            return []

        if destination not in self.graph:
            return []

        queue = [(0.0, start, [start])]

        visited = set()

        while queue:

            distance, node, path = heapq.heappop(
                queue
            )

            if node in visited:
                continue

            visited.add(node)

            if node == destination:
                return path

            for neighbor, cost in self.graph[node]:

                if neighbor not in visited:

                    heapq.heappush(
                        queue,
                        (
                            distance + cost,
                            neighbor,
                            path + [neighbor]
                        )
                    )

        return []

    # Find an intersection ahead of the vehicle
    def forward_node(self, car):

        angle = math.radians(car.heading)

        forward_x = math.cos(angle)
        forward_y = math.sin(angle)

        candidates = []

        for node_id, position in self.nodes.items():

            x, y = position

            dx = x - car.x
            dy = y - car.y

            forward_distance = (
                dx * forward_x
                + dy * forward_y
            )

            lateral_distance = abs(
                dx * forward_y
                - dy * forward_x
            )

            # Ignore intersections behind the SUV
            if forward_distance <= 0:
                continue

            # Ignore intersections on other roads
            if lateral_distance > 150:
                continue

            candidates.append((
                forward_distance,
                node_id
            ))

        if not candidates:
            return None

        return min(candidates)[1]

    # Select a GPS destination
    def set_destination(self, car, destination):

        start = self.forward_node(car)

        self.destination = destination
        self.route = []

        if start is None:

            self.status = "NO FORWARD INTERSECTION"

            return []

        if destination not in self.graph:

            self.status = "INVALID DESTINATION"

            return []

        self.route = self.shortest_path(
            start,
            destination
        )

        if self.route:

            self.status = "ROUTE READY"

        else:

            self.status = "NO ROUTE"

        return self.route

    # Calculate the total route distance
    def route_distance(self):

        distance = 0.0

        for index in range(len(self.route) - 1):

            first = self.nodes[
                self.route[index]
            ]

            second = self.nodes[
                self.route[index + 1]
            ]

            distance += math.hypot(
                second[0] - first[0],
                second[1] - first[1]
            )

        return distance

    # Draw the GPS minimap
    def draw_minimap(self, screen, car, roads):

        size = 240

        left = screen.get_width() - size - 15
        top = screen.get_height() - size - 15

        scale = size / 10000

        def project(x, y):

            return (
                int(left + size / 2 + x * scale),
                int(top + size / 2 + y * scale)
            )

        # Minimap background
        pygame.draw.rect(
            screen,
            (20, 25, 30),
            (left, top, size, size),
            border_radius=10
        )

        # Draw roads
        for x, y, width, height in roads.roads:

            px, py = project(x, y)

            pygame.draw.rect(
                screen,
                (90, 95, 100),
                (
                    px,
                    py,
                    max(2, int(width * scale)),
                    max(2, int(height * scale))
                )
            )

        # Draw GPS route
        if len(self.route) > 1:

            points = [
                project(*self.nodes[node])
                for node in self.route
            ]

            pygame.draw.lines(
                screen,
                (70, 230, 130),
                False,
                points,
                3
            )

        font = pygame.font.SysFont(None, 18)

        # Draw intersections
        for node_id, position in self.nodes.items():

            px, py = project(*position)

            color = (80, 170, 255)

            if node_id == self.destination:

                color = (255, 70, 70)

            pygame.draw.circle(
                screen,
                color,
                (px, py),
                5
            )

            label = font.render(
                str(node_id + 1),
                True,
                (255, 255, 255)
            )

            screen.blit(
                label,
                (px + 7, py - 7)
            )

        # Draw vehicle position
        px, py = project(car.x, car.y)

        angle = math.radians(car.heading)

        front = (
            px + math.cos(angle) * 9,
            py + math.sin(angle) * 9
        )

        rear_left = (
            px + math.cos(angle + 2.5) * 6,
            py + math.sin(angle + 2.5) * 6
        )

        rear_right = (
            px + math.cos(angle - 2.5) * 6,
            py + math.sin(angle - 2.5) * 6
        )

        pygame.draw.polygon(
            screen,
            (255, 220, 70),
            [
                front,
                rear_left,
                rear_right
            ]
        )

        # GPS title
        title = font.render(
            "GPS NAVIGATION",
            True,
            (255, 255, 255)
        )

        screen.blit(
            title,
            (left + 10, top + 10)
        )

        # Minimap border
        pygame.draw.rect(
            screen,
            (100, 110, 120),
            (left, top, size, size),
            2,
            border_radius=10
        )
