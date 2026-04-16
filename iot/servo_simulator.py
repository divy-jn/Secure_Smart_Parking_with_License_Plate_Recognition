from iot.servo_controller import get_servo_controller


def main() -> None:
    servo = get_servo_controller()
    servo.open_gate()


if __name__ == "__main__":
    main()
