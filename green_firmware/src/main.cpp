#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_LSM6DSO32.h>

Adafruit_LSM6DSO32 imu;

void setup() {
  Serial.begin(115200);  // baud is ignored over native USB, but the call is needed
  uint32_t start = millis();
  while (!Serial && millis() - start < 3000) delay(10);

  Wire.begin();            // default I2C pins for the XIAO (SDA=D4, SCL=D5)
  Wire.setClock(400000);   // 400 kHz fast mode

  if (!imu.begin_I2C()) {  // default address 0x6A
    while (true) {
      Serial.println("# ERROR: LSM6DSO32 not found - check wiring");
      delay(1000);
    }
  }

  imu.setAccelRange(LSM6DSO32_ACCEL_RANGE_32_G);
  imu.setGyroRange(LSM6DS_GYRO_RANGE_2000_DPS);
  imu.setAccelDataRate(LSM6DS_RATE_1_66K_HZ);
  imu.setGyroDataRate(LSM6DS_RATE_1_66K_HZ);

  Serial.println("# LSM6DSO32 ready: +-32 g, +-2000 dps, 1.66 kHz");
  Serial.println("# columns: t_us,ax,ay,az,gx,gy,gz");
}

void loop() {
  sensors_event_t accel, gyro, temp;
  imu.getEvent(&accel, &gyro, &temp);
  int64_t t_us = esp_timer_get_time();  // timestamp taken right after the read

  char buf[128];
  int n = snprintf(buf, sizeof(buf), "%lld,%.4f,%.4f,%.4f,%.5f,%.5f,%.5f\n",
                   (long long)t_us,
                   accel.acceleration.x, accel.acceleration.y, accel.acceleration.z,
                   gyro.gyro.x, gyro.gyro.y, gyro.gyro.z);
  Serial.write((const uint8_t *)buf, n);
}