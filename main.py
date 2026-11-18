import time
import onewire
import ds18x20
from machine import Pin, I2C, time_pulse_us
from calcs import getSpeedOfSound, getEchoDistance, getWheelSpeed, getStoppingDistance, shouldBrake
from pico_i2c_lcd import I2cLcd

BRAKE_DECEL = 4.0
DELAY = 0.2
MARGIN = 0.3
WHEEL_CIRCUMFERENCE = 0.2
MAX_DISTANCE = 4.0
READINGS_TO_BRAKE = 3

trig = Pin(0, Pin.OUT)
echo = Pin(1, Pin.IN)
hall = Pin(15, Pin.IN, Pin.PULL_UP)
resetButton = Pin(11, Pin.IN, Pin.PULL_UP)
screenButton = Pin(12, Pin.IN, Pin.PULL_UP)
brakeLed = Pin("LED", Pin.OUT)

i2c = I2C(1, sda=Pin(18), scl=Pin(19), freq=400000)
lcd = I2cLcd(i2c, i2c.scan()[0], 2, 16)
tempSensor = ds18x20.DS18X20(onewire.OneWire(Pin(14)))
roms = tempSensor.scan()
tempSensor.convert_temp()

pulses = 0


def countPulse(pin):
    global pulses
    pulses += 1


hall.irq(trigger=Pin.IRQ_FALLING, handler=countPulse)


def showLines(line1, line2):
    lcd.move_to(0, 0)
    lcd.putstr("{:<16}".format(line1)[:16])
    lcd.move_to(0, 1)
    lcd.putstr("{:<16}".format(line2)[:16])


def readDistance(soundSpeed):
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    echoTime = time_pulse_us(echo, 1, 30000)
    if echoTime < 0:
        return MAX_DISTANCE
    return getEchoDistance(echoTime / 1000000, soundSpeed)


tempC = 20
speed = 0
badReadings = 0
braking = False
screen = 0
lastScreenButton = 1
lastTempTime = time.ticks_ms()
lastSpeedTime = time.ticks_ms()

while True:
    now = time.ticks_ms()

    if time.ticks_diff(now, lastTempTime) > 1000:
        tempC = tempSensor.read_temp(roms[0])
        tempSensor.convert_temp()
        lastTempTime = now

    dist = readDistance(getSpeedOfSound(tempC))

    if shouldBrake(dist, speed, BRAKE_DECEL, DELAY, MARGIN):
        badReadings += 1
    else:
        badReadings = 0

    if badReadings >= READINGS_TO_BRAKE:
        braking = True

    if resetButton.value() == 0:
        braking = False
        badReadings = 0

    if screenButton.value() == 0 and lastScreenButton == 1:
        screen = 1 - screen
    lastScreenButton = screenButton.value()

    brakeLed.value(braking)

    if time.ticks_diff(now, lastSpeedTime) > 500:
        speed = getWheelSpeed(pulses, time.ticks_diff(now, lastSpeedTime) / 1000, WHEEL_CIRCUMFERENCE)
        pulses = 0
        lastSpeedTime = now

        if braking:
            showLines("E-BRAKE", "Dist {:.2f} m".format(dist))
        elif screen == 0:
            showLines("Spd {:.2f} m/s".format(speed), "Dist {:.2f} m".format(dist))
        else:
            showLines("Temp {:.1f} C".format(tempC), "Stop {:.2f} m".format(getStoppingDistance(BRAKE_DECEL, speed, DELAY)))

        print(dist, speed, tempC, braking)

    time.sleep_ms(50)
