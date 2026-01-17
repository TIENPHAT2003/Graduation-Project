/*
 * mpu9250.c
 *
 *  Created on: Jun 25, 2025
 *      Author: vutie
 */
//Includes
#include <stdio.h>
#include <stdbool.h>
#include <math.h>
//#include "tim.h"
#include "mpu9250.h"

// Hàm khởi tạo
uint8_t MPU9250_Init(I2C_HandleTypeDef *I2Cx) {
    uint8_t check, data;

    // Kiểm tra kết nối
    HAL_I2C_Mem_Read(I2Cx, MPU9250_ADDR, WHO_AM_I_MPU9250, 1, &check, 1, 100);
    if (check != 0x71) return 1;  // MPU9250 có WHO_AM_I = 0x71

    // Cấu hình MPU9250
    data = 0x00;  // Thoát chế độ sleep
    HAL_I2C_Mem_Write(I2Cx, MPU9250_ADDR, PWR_MGMT_1, 1, &data, 1, 100);

    data = 0x03;  // DLPF = 44Hz
    HAL_I2C_Mem_Write(I2Cx, MPU9250_ADDR, CONFIG, 1, &data, 1, 100);

    data = 0x00;  // Gyro ±250dps
    HAL_I2C_Mem_Write(I2Cx, MPU9250_ADDR, GYRO_CONFIG, 1, &data, 1, 100);

    data = 0x00;  // Accel ±2g
    HAL_I2C_Mem_Write(I2Cx, MPU9250_ADDR, ACCEL_CONFIG, 1, &data, 1, 100);

    // Cấu hình từ kế AK8963
    data = 0x02;  // Bypass mode để truy cập từ kế
    HAL_I2C_Mem_Write(I2Cx, MPU9250_ADDR, INT_PIN_CFG, 1, &data, 1, 100);
    HAL_Delay(10);

    data = 0x16;  // Continuous measurement mode 2 (100Hz)
    HAL_I2C_Mem_Write(I2Cx, AK8963_ADDR, AK8963_CNTL1, 1, &data, 1, 100);

    return 0;
}
void IMU_Init_Filter(IMU_Data_t *imuData) {
    imuData->filtered_Roll = 0;
    imuData->filtered_Pitch = 0;
    imuData->filtered_Yaw = 0;
}
void LowPassFilter(float *output, float input, float alpha) {
    *output = (1.0f - alpha) * (*output) + alpha * input;
}

void MPU9250_Read_All(I2C_HandleTypeDef *I2Cx, IMU_Data_t *imuData, IMU_Offset_t *imuOffset) {
    static float yaw_sum = 0;
    static uint16_t yaw_sample_count = 0;
    static uint8_t yaw_initialized = 0;

    uint8_t data[14];
    HAL_I2C_Mem_Read(I2Cx, MPU9250_ADDR, ACCEL_XOUT_H, 1, data, 14, 100);

    // Xử lý gia tốc
    imuData->Ax = (int16_t)(data[0] << 8 | data[1]) / ACCEL_SCALE_2G * 9.81f;
    imuData->Ay = (int16_t)(data[2] << 8 | data[3]) / ACCEL_SCALE_2G * 9.81f;
    imuData->Az = (int16_t)(data[4] << 8 | data[5]) / ACCEL_SCALE_2G * 9.81f;

    // Xử lý gyro
    imuData->Gx = (int16_t)(data[8] << 8 | data[9]) / GYRO_SCALE_250DPS * DEG_TO_RAD;
    imuData->Gy = (int16_t)(data[10] << 8 | data[11]) / GYRO_SCALE_250DPS * DEG_TO_RAD;
    imuData->Gz = (int16_t)(data[12] << 8 | data[13]) / GYRO_SCALE_250DPS * DEG_TO_RAD;

    // Đọc từ kế
    uint8_t mag_data[7];
    HAL_I2C_Mem_Read(I2Cx, AK8963_ADDR, AK8963_XOUT_L, 1, mag_data, 7, 100);
    if ((mag_data[6] & 0x08) == 0) {
        imuData->Mx = (((int16_t)(mag_data[1] << 8 | mag_data[0])) * MAG_SCALE - MAG_OFFSET_X) * MAG_SCALE_X;
        imuData->My = (((int16_t)(mag_data[3] << 8 | mag_data[2])) * MAG_SCALE - MAG_OFFSET_Y) * MAG_SCALE_Y;
        imuData->Mz = (((int16_t)(mag_data[5] << 8 | mag_data[4])) * MAG_SCALE - MAG_OFFSET_Z) * MAG_SCALE_Z;
    }

    // Tính góc Roll và Pitch
    imuData->Roll = atan2f(imuData->Ay, imuData->Az) * RAD_TO_DEG;
    imuData->Pitch = atan2f(-imuData->Ax, sqrtf(imuData->Ay * imuData->Ay + imuData->Az * imuData->Az)) * RAD_TO_DEG;

    // Tính góc Yaw (đã bù roll/pitch)
    float magX = imuData->Mx * cosf(imuData->Pitch * DEG_TO_RAD) +
                 imuData->Mz * sinf(imuData->Pitch * DEG_TO_RAD);
    float magY = imuData->Mx * sinf(imuData->Roll * DEG_TO_RAD) * sinf(imuData->Pitch * DEG_TO_RAD) +
                 imuData->My * cosf(imuData->Roll * DEG_TO_RAD) -
                 imuData->Mz * sinf(imuData->Roll * DEG_TO_RAD) * cosf(imuData->Pitch * DEG_TO_RAD);

    float yaw_raw = atan2f(-magY, magX) * RAD_TO_DEG;
    if (yaw_raw < 0) yaw_raw += 360.0f;

    // Ổn định Yaw khi mở nguồn (lấy trung bình N mẫu đầu)
    if (!yaw_initialized) {
        yaw_sum += yaw_raw;
        yaw_sample_count++;
        if (yaw_sample_count >= 50) {
            imuOffset->yaw_offset = yaw_sum / yaw_sample_count;
            yaw_initialized = 1;
        }
        imuData->Yaw = 0;  // Trước khi offset sẵn sàng
    } else {
        imuData->Yaw = yaw_raw - imuOffset->yaw_offset;
        if (imuData->Yaw < 0) imuData->Yaw += 360.0f;
        if (imuData->Yaw > 360.0f) imuData->Yaw -= 360.0f;
    }

    LowPassFilter(&imuData->filtered_Roll, imuData->Roll, ALPHA);
	LowPassFilter(&imuData->filtered_Pitch, imuData->Pitch, ALPHA);
//	LowPassFilter(&imuData->filtered_Yaw, imuData->Yaw, ALPHA);
    imuData->filtered_Roll = (int)imuData->filtered_Roll;
    imuData->filtered_Pitch = (int)imuData->filtered_Pitch;
//    imuData->filtered_Yaw = (int)imuData->filtered_Yaw;

    imuData->filtered_Yaw = (int)imuData->Yaw;
}

