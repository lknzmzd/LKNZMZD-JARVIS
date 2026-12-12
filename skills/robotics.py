from hardware import (
    servo_move,
    servo_group,
    eyes_idle,
    eyes_focus,
    blink_once,
    look_left,
    look_center,
    look_right,
)


def observer_idle():
    results = []
    results.append(eyes_idle())
    results.append(servo_group("eyelids", 90))
    results.append(look_center())
    return " | ".join(results)


def observer_focus():
    results = []
    results.append(eyes_focus())
    results.append(servo_group("eyelids", 60))
    results.append(look_center())
    return " | ".join(results)


def observer_blink():
    return blink_once()


def observer_look_left():
    return look_left()


def observer_look_center():
    return look_center()


def observer_look_right():
    return look_right()


def set_eye_group(angle: int):
    return servo_group("eyes", angle)


def set_eyelid_group(angle: int):
    return servo_group("eyelids", angle)


def open_eyelids():
    return servo_group("eyelids", 60)


def close_eyelids():
    return servo_group("eyelids", 120)


def eyes_wide():
    results = []
    results.append(servo_group("eyelids", 40))
    results.append(look_center())
    return " | ".join(results)


def eyes_sleep():
    results = []
    results.append(servo_group("eyelids", 140))
    results.append(look_center())
    return " | ".join(results)


def observer_alert():
    results = []
    results.append(eyes_focus())
    results.append(servo_group("eyelids", 45))
    results.append(look_center())
    return " | ".join(results)


def observer_suspicious_left():
    results = []
    results.append(eyes_focus())
    results.append(servo_group("eyelids", 70))
    results.append(look_left())
    return " | ".join(results)


def observer_suspicious_right():
    results = []
    results.append(eyes_focus())
    results.append(servo_group("eyelids", 70))
    results.append(look_right())
    return " | ".join(results)


def observer_scan():
    results = []
    results.append(look_left())
    results.append(look_center())
    results.append(look_right())
    results.append(look_center())
    return " | ".join(results)


def observer_wakeup():
    results = []
    results.append(close_eyelids())
    results.append(open_eyelids())
    results.append(observer_focus())
    return " | ".join(results)


def observer_sleep_mode():
    results = []
    results.append(close_eyelids())
    results.append(eyes_sleep())
    return " | ".join(results)