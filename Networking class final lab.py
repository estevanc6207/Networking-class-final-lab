"""
The Sensational - Complete Module 8 & 9
Pico 2 W Temperature Monitoring with MQTT, OLED, Alerts, and Servo Gauge
"""

import board
import time
import digitalio
import pwmio
import microcontroller
import adafruit_ahtx0
import busio
import neopixel
from adafruit_motor import servo
import wifi
import socketpool
import adafruit_minimqtt.adafruit_minimqtt as MQTT
import ssl
import os

# ========== CONFIGURATION ==========
# Temperature thresholds (in Fahrenheit)
OVER_TEMP_THRESHOLD = 82.4  # 28°C = 82.4°F - Adjust as needed
UPDATE_INTERVAL = 10  # seconds between readings

# Pin definitions
RGB_PIN = board.GP14
SERVO_PIN = board.GP6
USB_LAMP_PIN = board.GP22
BUZZER_PIN_1 = board.GP20
BUZZER_PIN_2 = board.GP21
FAN_PIN_1 = board.GP10  # Blows air
FAN_PIN_2 = board.GP11

# ========== HARDWARE SETUP ==========

# RGB LED setup (NeoPixel)
pixel = neopixel.NeoPixel(RGB_PIN, 1, brightness=0.3, auto_write=False)
pixel.fill((0, 0, 0))
pixel.show()

# Servo setup
pwm_servo = pwmio.PWMOut(SERVO_PIN, frequency=50)
servo_motor = servo.Servo(pwm_servo, min_pulse=500, max_pulse=2500)
servo_motor.angle = 0  # Start at 0 degrees

# USB Lamp relay setup
usb_lamp = digitalio.DigitalInOut(USB_LAMP_PIN)
usb_lamp.direction = digitalio.Direction.OUTPUT
usb_lamp.value = False

# Buzzer setup (dual pin)
buzzer1 = digitalio.DigitalInOut(BUZZER_PIN_1)
buzzer1.direction = digitalio.Direction.OUTPUT
buzzer1.value = False

buzzer2 = digitalio.DigitalInOut(BUZZER_PIN_2)
buzzer2.direction = digitalio.Direction.OUTPUT
buzzer2.value = False

# Fan motor setup (dual pin)
fan1 = digitalio.DigitalInOut(FAN_PIN_1)
fan1.direction = digitalio.Direction.OUTPUT
fan1.value = False

fan2 = digitalio.DigitalInOut(FAN_PIN_2)
fan2.direction = digitalio.Direction.OUTPUT
fan2.value = False

# I2C setup for AHT20
i2c = busio.I2C(board.GP5, board.GP4)  # SCL, SDA

# AHT20 Temperature & Humidity sensor
aht = adafruit_ahtx0.AHTx0(i2c)

# ========== WIFI SETUP ==========
print("Connecting to WiFi...")
wifi.radio.connect(
    os.getenv("CIRCUITPY_WIFI_SSID"),
    os.getenv("CIRCUITPY_WIFI_PASSWORD")
)
print(f"Connected! IP: {wifi.radio.ipv4_address}")

# ========== MQTT SETUP ==========
# Get Adafruit IO credentials from settings.toml
aio_username = os.getenv("AIO_USERNAME")
aio_key = os.getenv("AIO_KEY")
feed_name = os.getenv("FEED_DVC_NAME")

# Create socket pool
pool = socketpool.SocketPool(wifi.radio)

# MQTT feeds (will be auto-created on first publish)
feed_pico_temp = f"{aio_username}/feeds/pico-temp"
feed_ext_temp = f"{aio_username}/feeds/ext-temp"
feed_humidity = f"{aio_username}/feeds/humidity"

# MQTT callback functions
def connect(mqtt_client, userdata, flags, rc):
    print("Connected to Adafruit IO!")

def disconnect(mqtt_client, userdata, rc):
    print("Disconnected from Adafruit IO!")

def publish(mqtt_client, userdata, topic, pid):
    print(f"Published to {topic}")

# Setup MQTT Client
mqtt_client = MQTT.MQTT(
    broker="io.adafruit.com",
    port=1883,  # Non-SSL port (more reliable)
    username=aio_username,
    password=aio_key,
    socket_pool=pool,
    is_ssl=False,  # Disable SSL for better compatibility
    keep_alive=60,
)

# Setup callbacks
mqtt_client.on_connect = connect
mqtt_client.on_disconnect = disconnect
mqtt_client.on_publish = publish

# Connect to MQTT broker with retry logic
print("Connecting to Adafruit IO...")
max_retries = 3
retry_count = 0

while retry_count < max_retries:
    try:
        mqtt_client.connect()
        print("✓ Connected to Adafruit IO!")
        break
    except Exception as e:
        retry_count += 1
        print(f"Connection attempt {retry_count} failed: {e}")
        if retry_count < max_retries:
            print(f"Retrying in 5 seconds...")
            time.sleep(5)
        else:
            print("Failed to connect to Adafruit IO after multiple attempts")
            print("Please check your credentials in settings.toml")
            print(f"Username: {aio_username}")
            print("Continuing without MQTT...")
            mqtt_client = None

# ========== STARTUP TEST ==========
print("\n=== STARTUP SYSTEM TEST ===\n")

# Test 1: RGB LED
print("Testing RGB LED...")
pixel.fill((255, 0, 0))  # Red
pixel.show()
time.sleep(0.5)
pixel.fill((0, 255, 0))  # Green
pixel.show()
time.sleep(0.5)
pixel.fill((0, 0, 255))  # Blue
pixel.show()
time.sleep(0.5)
pixel.fill((0, 0, 0))  # Off
pixel.show()
print("✓ RGB LED test complete")

# Test 2: Buzzer
print("Testing Buzzer...")
buzzer1.value = True
buzzer2.value = True
time.sleep(0.5)
buzzer1.value = False
buzzer2.value = False
print("✓ Buzzer test complete")

# Test 3: USB Lamp
print("Testing USB Lamp...")
usb_lamp.value = True
time.sleep(0.5)
usb_lamp.value = False
print("✓ USB Lamp test complete")

# Test 4: Fan Motor
print("Testing Fan Motor...")
fan1.value = True  # Blow air
fan2.value = False
time.sleep(1)
fan1.value = False
fan2.value = False
print("✓ Fan Motor test complete")

# Test 5: Servo sweep
print("Testing Servo...")
for angle in [0, 45, 90, 135, 180, 90, 0]:
    servo_motor.angle = angle
    time.sleep(0.3)
print("✓ Servo test complete")

# Test 6: Sensor reading
print("Testing Sensors...")
try:
    test_pico_temp = celsius_to_fahrenheit(microcontroller.cpu.temperature)
    test_ext_temp = celsius_to_fahrenheit(aht.temperature)
    test_humidity = aht.relative_humidity
    print(f"  Pico Temp: {test_pico_temp:.1f}°F")
    print(f"  External Temp: {test_ext_temp:.1f}°F")
    print(f"  Humidity: {test_humidity:.1f}%")
    print("✓ Sensor test complete")
except Exception as e:
    print(f"✗ Sensor test failed: {e}")

print("\n=== ALL TESTS COMPLETE ===\n")
time.sleep(1)

# ========== HELPER FUNCTIONS ==========

def celsius_to_fahrenheit(celsius):
    """Convert Celsius to Fahrenheit"""
    return (celsius * 9/5) + 32

def map_temp_to_servo(temp_f, min_temp=59, max_temp=104):
    """Map temperature in Fahrenheit to servo angle (0-180 degrees)
    Default range: 59°F (15°C) to 104°F (40°C)
    """
    angle = ((temp_f - min_temp) / (max_temp - min_temp)) * 180
    angle = max(0, min(180, angle))  # Clamp to 0-180
    return angle

def flash_alert():
    """Flash RGB LEDs and turn on buzzer, USB lamp, and fan"""
    # Red flashing with alerts
    for _ in range(3):
        pixel.fill((255, 0, 0))
        pixel.show()
        buzzer1.value = True
        buzzer2.value = True
        usb_lamp.value = True
        fan1.value = True  # Turn on fan to blow air
        fan2.value = False
        time.sleep(0.3)
        pixel.fill((0, 0, 0))
        pixel.show()
        buzzer1.value = False
        buzzer2.value = False
        usb_lamp.value = False
        fan1.value = False
        fan2.value = False
        time.sleep(0.3)

def clear_alert():
    """Turn off all alert indicators"""
    pixel.fill((0, 255, 0))  # Green = OK
    pixel.show()
    buzzer1.value = False
    buzzer2.value = False
    usb_lamp.value = False
    fan1.value = False
    fan2.value = False

# ========== MAIN LOOP ==========
tx_counter = 0
print("\n=== The Sensational - Running ===\n")

while True:
    try:
        # Read sensors
        pico_temp_c = microcontroller.cpu.temperature
        ext_temp_c = aht.temperature
        humidity = aht.relative_humidity
        
        # Convert to Fahrenheit
        pico_temp = celsius_to_fahrenheit(pico_temp_c)
        ext_temp = celsius_to_fahrenheit(ext_temp_c)
        
        # Update servo gauge based on external temperature in Fahrenheit
        servo_angle = map_temp_to_servo(ext_temp)
        servo_motor.angle = servo_angle
        
        # Check for over-temperature condition
        if ext_temp > OVER_TEMP_THRESHOLD:
            print(f"⚠️  ALERT! Temperature {ext_temp:.1f}°F exceeds threshold!")
            flash_alert()
        else:
            clear_alert()
        
        # Publish to MQTT
        print(f"\n--- Reading #{tx_counter + 1} ---")
        print(f"Pico Temp: {pico_temp:.2f}°F")
        print(f"External Temp: {ext_temp:.2f}°F")
        print(f"Humidity: {humidity:.2f}%")
        print(f"Servo Angle: {servo_angle:.1f}°")
        
        if mqtt_client:
            try:
                mqtt_client.publish(feed_pico_temp, f"{pico_temp:.2f}")
                mqtt_client.publish(feed_ext_temp, f"{ext_temp:.2f}")
                mqtt_client.publish(feed_humidity, f"{humidity:.2f}")
                print("✓ Published to MQTT")
            except Exception as e:
                print(f"MQTT publish error: {e}")
        else:
            print("(MQTT disabled - not publishing)")
        
        tx_counter += 1
        
        # Wait before next reading
        time.sleep(UPDATE_INTERVAL)
        
    except Exception as e:
        print(f"Error: {e}")
        # Brief pause before retry
        time.sleep(5)
        if mqtt_client:
            try:
                mqtt_client.reconnect()
            except:
                pass