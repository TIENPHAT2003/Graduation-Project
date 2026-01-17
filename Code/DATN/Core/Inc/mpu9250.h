/*
 * mpu9250.h
 *
 *  Created on: Jun 25, 2025
 *      Author: vutie
 */

#ifndef INC_MPU9250_H_
#define INC_MPU9250_H_

#include <stdint.h>
#include "mpu9250_defs.h"
#include "main.h"

typedef struct {
    float roll_offset;
    float pitch_offset;
    float yaw_offset;
    uint8_t is_yaw_reset;
} IMU_Offset_t;

// Cấu trúc dữ liệu
typedef struct {
    float Roll, Pitch, Yaw;    // Góc tính bằng độ
    float Ax, Ay, Az;          // Gia tốc (m/s²)
    float Gx, Gy, Gz;          // Tốc độ góc (rad/s)
    float Mx, My, Mz;          // Từ trường (uT)
    float filtered_Roll, filtered_Pitch, filtered_Yaw;
} IMU_Data_t;

uint8_t MPU9250_Init(I2C_HandleTypeDef *I2Cx);
void LowPassFilter(float *output, float input, float alpha);
void IMU_Init_Filter(IMU_Data_t *imuData);
void MPU9250_Read_All(I2C_HandleTypeDef *I2Cx, IMU_Data_t *imuData, IMU_Offset_t *imuOffset);


#endif /* INC_MPU9250_H_ */
