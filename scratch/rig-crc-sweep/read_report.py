import serial, sys, time
secs = float(sys.argv[1]); reset = len(sys.argv) > 3
p = serial.Serial(); p.port = sys.argv[2]; p.baudrate = 115200; p.timeout = 0.2; p.dtr = False; p.rts = False
p.open()
if reset:
    p.rts = True; time.sleep(0.1); p.rts = False
end = time.time() + secs; b = b""
while time.time() < end: b += p.read(4096)
p.close()
print(b.decode("utf-8", "replace"))
