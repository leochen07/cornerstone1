import time
from machine import Pin, SoftI2C, time_pulse_us
from calcs import getEchoDistance, getWheelSpeed, getStoppingDistance, shouldBrake
from pico_i2c_lcd import I2cLcd

BRAKE_DECEL = 4.0
DELAY = 0.2
MARGIN = 0.3
WHEEL_CIRCUMFERENCE = 0.2
MAX_DISTANCE = 4.0
SOUND_SPEED = 343
READINGS_TO_BRAKE = 3

trig = Pin(3, Pin.OUT)
echo = Pin(2, Pin.IN)
hall = Pin(0, Pin.IN, Pin.PULL_UP)
resetButton = Pin(14, Pin.IN, Pin.PULL_UP)
screenButton = Pin(10, Pin.IN, Pin.PULL_UP)
brakeLed = Pin("LED", Pin.OUT)

i2c = SoftI2C(sda=Pin(7), scl=Pin(8), freq=400000)
lcd = I2cLcd(i2c, i2c.scan()[0], 2, 16)

pulses = 0
totalPulses = 0


def countPulse(pin):
    global pulses, totalPulses
    pulses += 1
    totalPulses += 1


hall.irq(trigger=Pin.IRQ_FALLING, handler=countPulse)


def showLines(line1, line2):
    lcd.move_to(0, 0)
    lcd.putstr("{:<16}".format(line1)[:16])
    lcd.move_to(0, 1)
    lcd.putstr("{:<16}".format(line2)[:16])


def readDistance():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    echoTime = time_pulse_us(echo, 1, 30000)
    if echoTime < 0:
        return MAX_DISTANCE
    return getEchoDistance(echoTime / 1000000, SOUND_SPEED)


speed = 0
badReadings = 0
braking = False
screen = 0
debug = False
lastRight = False
lastBoth = False
lastSpeedTime = time.ticks_ms()

while True:
    now = time.ticks_ms()

    dist = readDistance()

    if shouldBrake(dist, speed, BRAKE_DECEL, DELAY, MARGIN):
        badReadings += 1
    else:
        badReadings = 0

    if badReadings >= READINGS_TO_BRAKE:
        braking = True

    left = resetButton.value() == 0
    right = screenButton.value() == 0

    if left and right and not lastBoth:
        debug = not debug
    elif not debug:
        if left:
            braking = False
            badReadings = 0
        if right and not lastRight:
            screen = 1 - screen
    lastBoth = left and right
    lastRight = right

    if debug:
        brakeLed.value(hall.value() == 0)
    else:
        brakeLed.value(braking)

    if time.ticks_diff(now, lastSpeedTime) > (200 if debug else 500):
        speed = getWheelSpeed(pulses, time.ticks_diff(now, lastSpeedTime) / 1000, WHEEL_CIRCUMFERENCE)
        pulses = 0
        lastSpeedTime = now

        if debug:
            showLines("Dist {:.2f} m".format(dist), "Mag {} L{} R{}".format(totalPulses, int(left), int(right)))
        elif braking:
            showLines("E-BRAKE", "Dist {:.2f} m".format(dist))
        elif screen == 0:
            showLines("Spd {:.2f} m/s".format(speed), "Dist {:.2f} m".format(dist))
        else:
            showLines("Stop {:.2f} m".format(getStoppingDistance(BRAKE_DECEL, speed, DELAY)), "Dist {:.2f} m".format(dist))

        print(dist, speed, braking, debug, int(left), int(right), totalPulses)

    time.sleep_ms(50)
