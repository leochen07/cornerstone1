import time


class Lcd:
    def __init__(self, i2c, addr=0x27):
        self.i2c = i2c
        self.addr = addr
        time.sleep_ms(50)
        for _ in range(3):
            self.sendNibble(0x30, 0)
            time.sleep_ms(5)
        self.sendNibble(0x20, 0)
        self.command(0x28)
        self.command(0x0C)
        self.command(0x06)
        self.command(0x01)
        time.sleep_ms(2)

    def write(self, data):
        self.i2c.writeto(self.addr, bytes([data | 0x08]))

    def sendNibble(self, nibble, rs):
        self.write(nibble | rs)
        self.write(nibble | rs | 0x04)
        self.write(nibble | rs)

    def send(self, byte, rs):
        self.sendNibble(byte & 0xF0, rs)
        self.sendNibble((byte << 4) & 0xF0, rs)

    def command(self, cmd):
        self.send(cmd, 0)

    def show(self, line1, line2):
        self.command(0x80)
        for c in "{:<16}".format(line1)[:16]:
            self.send(ord(c), 1)
        self.command(0xC0)
        for c in "{:<16}".format(line2)[:16]:
            self.send(ord(c), 1)
