
import pygame

from camera import Camera
from vehicle import Vehicle
from roads import RoadNetwork
from world import World
from collisions import CollisionSystem
from sensors import SensorSystem
from safety import SafetySystem
from obstacles import ObstacleManager
from prediction import PredictionSystem
from avoidance import AvoidanceSystem
from autopilot import Autopilot
from navigation import NavigationSystem


pygame.init()

WIDTH, HEIGHT = 1100, 750

screen = pygame.display.set_mode((WIDTH, HEIGHT))

pygame.display.set_caption(
    "Self-Driving — GPS Navigation"
)

clock = pygame.time.Clock()

camera = Camera(WIDTH, HEIGHT)

font = pygame.font.SysFont(None, 26)


# VEHICLE
car = Vehicle(x=37.5, y=0)


# WORLD
roads = RoadNetwork()

world = World(roads)


# DYNAMIC OBSTACLES
obstacles = ObstacleManager()

world.obstacles = obstacles


# SAFETY SYSTEMS
collisions = CollisionSystem(world)

sensors = SensorSystem()

safety = SafetySystem()

prediction = PredictionSystem()

predicted_risk = None


# OBSTACLE AVOIDANCE
avoidance = AvoidanceSystem()

show_paths = True


# AUTOPILOT
autopilot = Autopilot()


# GPS NAVIGATION
navigation = NavigationSystem()

navigation.build_map(roads)

show_minimap = True


# SENSOR SETTINGS
sensors.long_range = 280

show_sensors = True

pause_obstacles = False


# STATISTICS
collision = None

collision_count = 0

braking_count = 0

warning_timer = 0.0

warning_message = ""


def sensor_text(name, reading):

    if reading is None:

        return (
            f"{name}: CLEAR",
            (100, 220, 150)
        )

    return (
        f"{name}: {reading['type']} "
        f"{reading['distance']:.0f} px",
        (255, 100, 100)
    )


running = True


# MAIN SIMULATION LOOP
while running:

    dt = min(
        clock.tick(60) / 1000.0,
        0.05
    )

    # HANDLE EVENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:

            running = False

        if event.type == pygame.KEYDOWN:

            # Exit
            if event.key == pygame.K_ESCAPE:

                running = False

            # Toggle sensors
            if event.key == pygame.K_s:

                show_sensors = not show_sensors

            # Toggle alternative paths
            if event.key == pygame.K_v:

                show_paths = not show_paths

            # Change driving mode
            if event.key == pygame.K_m:

                autopilot.cycle_mode()

            # Toggle GPS minimap
            if event.key == pygame.K_g:

                show_minimap = not show_minimap

            # Select GPS destination
            if pygame.K_1 <= event.key <= pygame.K_6:

                destination = (
                    event.key - pygame.K_1
                )

                navigation.set_destination(
                    car,
                    destination
                )

                autopilot.set_destination(
                    car,
                    navigation,
                    roads
                )

            # Clear GPS destination
            if event.key == pygame.K_0:

                navigation.route = []

                navigation.destination = None

                navigation.status = "NO DESTINATION"

                autopilot.clear_destination()

            # Emergency manual stop
            if event.key == pygame.K_SPACE:

                autopilot.set_mode("MANUAL")

                car.speed = 0.0

            # Toggle emergency braking
            if event.key == pygame.K_b:

                safety.enabled = not safety.enabled

            # Pause moving obstacles
            if event.key == pygame.K_p:

                pause_obstacles = not pause_obstacles

            # Reset simulation
            if event.key == pygame.K_r:

                car = Vehicle(
                    x=37.5,
                    y=0
                )

                safety = SafetySystem()

                autopilot = Autopilot()

                navigation = NavigationSystem()

                navigation.build_map(roads)

                obstacles.generate()

                pause_obstacles = False

                predicted_risk = None

                collision = None

                collision_count = 0

                braking_count = 0

                warning_timer = 0.0

                warning_message = ""

    # MANUAL DRIVING CONTROLS
    keys = pygame.key.get_pressed()

    throttle = (
        int(keys[pygame.K_UP])
        - int(keys[pygame.K_DOWN])
    )

    steering = (
        int(keys[pygame.K_RIGHT])
        - int(keys[pygame.K_LEFT])
    )

    # UPDATE MOVING OBSTACLES
    if not pause_obstacles:

        obstacles.update(dt)

    # SENSE: READ SENSOR DATA
    readings = sensors.read(
        car,
        world
    )

    # THINK: PREDICT PEDESTRIAN MOVEMENT
    predicted_risk = prediction.predict(
        car,
        obstacles,
        paused=pause_obstacles
    )

    previous_braking = safety.active

    # DETECT OBSTACLES
    detected_objects = sensors.get_obstacles(
        world
    )

    # Emergency braking must remain enabled
    # during autonomous driving
    if autopilot.mode != "MANUAL":

        safety.enabled = True

    # AUTONOMOUS DRIVING CONTROLLER
    throttle, steering = autopilot.update(
        car,
        roads,
        avoidance,
        detected_objects,
        predicted_risk,
        throttle,
        steering
    )

    # PREVENT UNINTENDED REVERSING
    if autopilot.mode != "MANUAL":

        if car.speed <= 0 and throttle < 0:

            throttle = 0

    # AUTOMATIC EMERGENCY BRAKING
    throttle = safety.update(
        car,
        readings,
        throttle
    )

    # PREDICTIVE EMERGENCY BRAKING
    if safety.enabled and predicted_risk is not None:

        if car.speed > 0:

            stopping_time = (
                car.speed / car.braking
                + safety.reaction_time
                + 0.5
            )

            if predicted_risk["time"] <= stopping_time:

                throttle = -1

                safety.active = True

                safety.brake_locked = True

                safety.reason = (
                    "PREDICTED PEDESTRIAN"
                )

    # Count emergency braking activations
    if safety.active and not previous_braking:

        braking_count += 1

    # SAVE PREVIOUS VEHICLE POSITION
    previous_x = car.x

    previous_y = car.y

    # ACT: UPDATE VEHICLE
    car.update(
        throttle,
        steering,
        dt
    )

    safety.prevent_unwanted_reverse(car)

    if autopilot.mode != "MANUAL":

        car.speed = max(
            0.0,
            car.speed
        )

    # PHYSICAL COLLISION DETECTION
    previous_collision = collision

    collision = collisions.resolve(
        car,
        previous_x,
        previous_y
    )

    if collision:

        if previous_collision is None:

            collision_count += 1

        warning_message = (
            f"COLLISION: {collision}"
        )

        warning_timer = 2.0

    else:

        warning_timer = max(
            0,
            warning_timer - dt
        )

    # REFRESH SENSOR READINGS
    readings = sensors.read(
        car,
        world
    )

    # UPDATE CAMERA
    camera.follow(car)

    # DETECT TERRAIN
    on_road = roads.is_on_road(
        car.x,
        car.y
    )

    # DRAW ENVIRONMENT
    screen.fill(
        (72, 115, 65)
    )

    roads.draw(
        screen,
        camera
    )

    # DRAW SENSOR ZONES
    if show_sensors:

        sensors.draw(
            screen,
            camera,
            car,
            readings
        )

    # DRAW WORLD AND VEHICLE
    world.draw(
        screen,
        camera,
        car
    )

    # DRAW ALTERNATIVE DRIVING PATHS
    if show_paths:

        detected_objects = sensors.get_obstacles(
            world
        )

        avoidance.draw(
            screen,
            camera,
            car,
            detected_objects
        )

    # DRAW DYNAMIC OBSTACLES
    obstacles.draw(
        screen,
        camera,
        car
    )

    # VISUALIZE PREDICTED DANGER
    if show_sensors and predicted_risk is not None:

        risk_position = camera.project(
            predicted_risk["x"],
            predicted_risk["y"]
        )

        car_position = camera.project(
            car.x,
            car.y
        )

        pygame.draw.line(
            screen,
            (255, 70, 70),
            car_position,
            risk_position,
            2
        )

        pygame.draw.circle(
            screen,
            (255, 70, 70),
            risk_position,
            22,
            3
        )

    # DASHBOARD BACKGROUND
    pygame.draw.rect(
        screen,
        (20, 23, 28),
        (15, 15, 360, 630),
        border_radius=12
    )

    # TERRAIN INFORMATION
    terrain = (
        "ASPHALT"
        if on_road
        else "OFF-ROAD"
    )

    terrain_color = (
        (100, 220, 150)
        if on_road
        else (240, 180, 70)
    )

    # SENSOR INFORMATION
    long_text, long_color = sensor_text(
        "LONG",
        readings["long"]
    )

    short_text, short_color = sensor_text(
        "SHORT",
        readings["short"]
    )

    # EMERGENCY BRAKING STATUS
    if not safety.enabled:

        safety_status = "DISABLED"

        safety_color = (255, 180, 70)

    elif safety.active:

        safety_status = "BRAKING"

        safety_color = (255, 80, 80)

    else:

        safety_status = "READY"

        safety_color = (100, 220, 150)

    # PEDESTRIAN INFORMATION
    pedestrian_count = sum(
        obj.kind == "PEDESTRIAN"
        for obj in obstacles.objects
    )

    movement_status = (
        "PAUSED"
        if pause_obstacles
        else "ACTIVE"
    )

    # GPS INFORMATION
    if autopilot.gps_requested:

        gps_text = (
            f"GPS: {autopilot.gps.progress():.0f}%"
        )

        if autopilot.gps.arrived:

            gps_text = "GPS: DESTINATION REACHED"

        gps_color = (100, 220, 150)

    else:

        gps_text = "GPS: NO DESTINATION"

        gps_color = (200, 200, 200)

    if navigation.destination is not None:

        destination_text = (
            f"Destination: "
            f"{navigation.destination + 1}"
        )

    else:

        destination_text = "Destination: NONE"

    # DASHBOARD CONTENT
    dashboard = [

        (
            f"Speed: {abs(car.speed):.0f} px/s",
            (255, 255, 255)
        ),

        (
            f"MODE: {autopilot.mode}",
            (100, 220, 150)
        ),

        (
            f"AI: {autopilot.status}",
            (100, 200, 255)
        ),

        (
            gps_text,
            gps_color
        ),

        (
            destination_text,
            (100, 200, 255)
        ),

        (
            f"Terrain: {terrain}",
            terrain_color
        ),

        (
            f"X: {car.x:.0f}  Y: {car.y:.0f}",
            (200, 200, 200)
        ),

        (
            f"FPS: {clock.get_fps():.0f}",
            (200, 200, 200)
        ),

        (
            f"Collisions: {collision_count}",
            (255, 100, 100)
            if collision_count > 0
            else (100, 220, 150)
        ),

        (
            long_text,
            long_color
        ),

        (
            short_text,
            short_color
        ),

        (
            f"AEB: {safety_status}",
            safety_color
        ),

        (
            f"Brake activations: {braking_count}",
            (200, 200, 200)
        ),

        (
            f"Safety distance: "
            f"{safety.required_distance:.0f} px",
            (200, 200, 200)
        ),

        (
            f"Pedestrians: {pedestrian_count}",
            (100, 200, 255)
        ),

        (
            f"Obstacles: {movement_status}",
            (100, 200, 255)
        ),

        (
            "B: Emergency braking",
            (200, 200, 200)
        ),

        (
            "S: Sensors | P: Pause | V: Paths",
            (200, 200, 200)
        ),

        (
            "M: Mode | SPACE: Stop | R: Reset",
            (200, 200, 200)
        ),

        (
            "1-6: Destination | 0: Clear | G: GPS",
            (200, 200, 200)
        )

    ]

    # DRAW DASHBOARD TEXT
    for i, (message, color) in enumerate(dashboard):

        text = font.render(
            message,
            True,
            color
        )

        screen.blit(
            text,
            (30, 30 + i * 30)
        )

    # EMERGENCY WARNINGS
    alert = None

    if warning_timer > 0:

        alert = warning_message

    elif safety.active:

        alert = (
            "AUTO BRAKING: "
            + safety.reason
        )

    if alert:

        pygame.draw.rect(
            screen,
            (170, 35, 35),
            (390, 20, 600, 55),
            border_radius=10
        )

        warning_text = font.render(
            alert,
            True,
            (255, 255, 255)
        )

        warning_rect = warning_text.get_rect(
            center=(690, 47)
        )

        screen.blit(
            warning_text,
            warning_rect
        )

    # DRAW GPS MINIMAP
    if show_minimap:

        navigation.draw_minimap(
            screen,
            car,
            roads
        )

    # REFRESH DISPLAY
    pygame.display.flip()


pygame.quit()
