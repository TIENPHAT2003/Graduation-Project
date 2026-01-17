/*
 * mp9250_defs.h
 *
 *  Created on: Jun 25, 2025
 *      Author: vutie
 */

#ifndef INC_MP9250_DEFS_H_
#define INC_MP9250_DEFS_H_
#define MPU9250_ADDR         0x68 << 1
#define AK8963_ADDR          0x0C << 1
#define WHO_AM_I_MPU9250     0x75
#define PWR_MGMT_1           0x6B
#define CONFIG               0x1A
#define GYRO_CONFIG          0x1B
#define ACCEL_CONFIG         0x1C
#define ACCEL_XOUT_H         0x3B
#define GYRO_XOUT_H          0x43
#define INT_PIN_CFG          0x37
#define AK8963_CNTL1         0x0A
#define AK8963_ST1           0x02
#define AK8963_XOUT_L        0x03

// Hằng số chuyển đổi
#define RAD_TO_DEG           (180.0f / M_PI)
#define DEG_TO_RAD           (M_PI / 180.0f)
#define GYRO_SCALE_250DPS    (131.0f)    // LSB/(dps)
#define ACCEL_SCALE_2G       (16384.0f)  // LSB/g
#define MAG_SCALE            (0.15f)     // uT/LSB

#define ALPHA 0.1f

// Hard iron offsets (điều chỉnh theo thực tế)
#define MAG_OFFSET_X    20.0f
#define MAG_OFFSET_Y    15.0f
#define MAG_OFFSET_Z    10.0f

// Optional: soft iron scale (nếu muốn làm thêm bước 2)
#define MAG_SCALE_X     1.0f
#define MAG_SCALE_Y     1.1f
#define MAG_SCALE_Z     0.9f
#endif /* INC_MP9250_DEFS_H_ */
