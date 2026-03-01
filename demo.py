import time, sys
from gpiozero import DigitalOutputDevice

TIME_MAN=15
TIME_BLINK=15
TIME_HAND=30

man = DigitalOutputDevice(22)
hand = DigitalOutputDevice(6)

man.off()
hand.off()

try:
    while(True):
        hand.blink(0.5,0.5,TIME_BLINK,False)
        hand.on()
        time.sleep(TIME_HAND)
        hand.off()
        man.on()
        time.sleep(TIME_MAN)
        man.off()
except KeyboardInterrupt:
    print("Interrupted")
    sys.exit(0)
finally:
    print("Cleaning up")
    man.off()
    hand.off()
