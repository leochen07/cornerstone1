def getVel(dist, time):
    return dist / time


def getStoppingTime(brakeDecel, vel):
    return vel / brakeDecel


def getStoppingDistance(brakeDecel, vel, delay):
    return vel**2 / (2 * brakeDecel) + vel * delay


def getEchoDistance(echoTime, soundSpeed):
    return echoTime * soundSpeed / 2


def getWheelSpeed(pulses, time, wheelCircumference):
    return pulses * wheelCircumference / time


def shouldBrake(dist, vel, brakeDecel, delay, margin):
    return vel > 0 and dist < getStoppingDistance(brakeDecel, vel, delay) + margin
