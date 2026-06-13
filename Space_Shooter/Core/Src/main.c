/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */
/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
#include "ai_brain.h"
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */

/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/
TIM_HandleTypeDef htim2;

UART_HandleTypeDef huart1;
/* USER CODE BEGIN PV */

int32_t simulated_encoder = 0;
int32_t last_transmitted_encoder = -999;

static uint8_t last_button_state = GPIO_PIN_SET;

typedef struct {
          uint8_t x;
          uint8_t y;
} Enemy_t;

typedef struct {
          uint8_t x;
          uint8_t y;
} Bullet_t;

typedef struct {
          uint8_t player_x;
          uint8_t bullet_flag;
          Enemy_t enemies[5];
          Bullet_t bullets[3];
} GameState_t;

uint8_t rx_buffer[19];
GameState_t game_state;

volatile uint8_t new_data = 0;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_TIM2_Init(void);
static void MX_USART1_UART_Init(void);
/* USER CODE BEGIN PFP */

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_TIM2_Init();
  MX_USART1_UART_Init();
  /* USER CODE BEGIN 2 */
  HAL_TIM_Encoder_Start(&htim2, TIM_CHANNEL_ALL);
  TIM2->CNT = 32768;

  HAL_UART_Receive_IT(&huart1, rx_buffer, 19);
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */

  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
	  if(new_data == 1) {
		  __disable_irq();
		  GameState_t local_state = game_state;
		  __enable_irq();

		  new_data = 0;

		  HAL_GPIO_TogglePin(GPIOC, GPIO_PIN_13);

		  float nn_inputs[6] = {0.0f};

		  nn_inputs[0] = (float)local_state.player_x / 117.0f;

		  uint8_t closest_enemy_y = 0;
		  uint8_t closest_enemy_x = 0;
		  bool enemy_found = false;

		  for(int i = 0; i < 5; i++) {
			  if(local_state.enemies[i].y != 127) {
				  if(local_state.enemies[i].y >= closest_enemy_y) {
					  closest_enemy_y = local_state.enemies[i].y;
					  closest_enemy_x = local_state.enemies[i].x;
					  enemy_found = true;
				  }
			  }
		  }

		  if(enemy_found) {
			  nn_inputs[1] = (float)closest_enemy_x / 120.0f;
			  nn_inputs[2] = (float)closest_enemy_y / 51.0f;
		  }

		  nn_inputs[3] = (float)local_state.bullet_flag;

		  uint8_t closest_bullet_y = 255;
		  uint8_t closest_bullet_x = 0;
		  bool bullet_found = false;

		  for(int i = 0; i < 3; i++) {
			  if(local_state.bullets[i].y != 127) {
				  if(local_state.bullets[i].y < closest_bullet_y) {
					  closest_bullet_y = local_state.bullets[i].y;
					  closest_bullet_x = local_state.bullets[i].x;
					  bullet_found = true;
				  }
			  }
		  }
		  if(bullet_found) {
			  nn_inputs[4] = (float)closest_bullet_x / 122.0f;
			  nn_inputs[5] = (float)closest_bullet_y / 53.0f;
		  }


		  uint8_t ai_action = get_ai_action(nn_inputs);
		  uint8_t sim_button = 0;


		  switch(ai_action) {
		  case 0:
			  simulated_encoder--;
			  break;
		  case 1:
			  break;
		  case 2:
			  simulated_encoder++;
			  break;
		  case 3:
			  simulated_encoder--;
			  sim_button = 1;
			  break;
		  case 4:
			  sim_button = 1;
			  break;
		  case 5:
			  simulated_encoder++;
			  sim_button = 1;
			  break;
		  }


		  if ((simulated_encoder != last_transmitted_encoder) || (sim_button == 1)) {

				char uart_buf[20];
				int len = sprintf(uart_buf, "%ld;%d\r\n", simulated_encoder, sim_button);
				HAL_UART_Transmit(&huart1, (uint8_t*)uart_buf, len, HAL_MAX_DELAY);

				// Update our tracker so we don't spam the same coordinate
				last_transmitted_encoder = simulated_encoder;
		  }
	  }

	  uint8_t button_state = HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_8);

	  if(button_state == GPIO_PIN_RESET &&
	     last_button_state == GPIO_PIN_SET)
	  {
	      char uart_buf[20];

	      int len = sprintf(uart_buf,
	                        "%ld;%d\r\n",
	                        simulated_encoder,
	                        1);

	      HAL_UART_Transmit(&huart1,
	                        (uint8_t*)uart_buf,
	                        len,
	                        HAL_MAX_DELAY);
	  }

	  last_button_state = button_state;



  }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.HSEPredivValue = RCC_HSE_PREDIV_DIV1;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLMUL = RCC_PLL_MUL9;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_2) != HAL_OK)
  {
    Error_Handler();
  }
}

/**
  * @brief TIM2 Initialization Function
  * @param None
  * @retval None
  */
static void MX_TIM2_Init(void)
{

  /* USER CODE BEGIN TIM2_Init 0 */

  /* USER CODE END TIM2_Init 0 */

  TIM_Encoder_InitTypeDef sConfig = {0};
  TIM_MasterConfigTypeDef sMasterConfig = {0};

  /* USER CODE BEGIN TIM2_Init 1 */

  /* USER CODE END TIM2_Init 1 */
  htim2.Instance = TIM2;
  htim2.Init.Prescaler = 0;
  htim2.Init.CounterMode = TIM_COUNTERMODE_UP;
  htim2.Init.Period = 65535;
  htim2.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1;
  htim2.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
  sConfig.EncoderMode = TIM_ENCODERMODE_TI12;
  sConfig.IC1Polarity = TIM_ICPOLARITY_RISING;
  sConfig.IC1Selection = TIM_ICSELECTION_DIRECTTI;
  sConfig.IC1Prescaler = TIM_ICPSC_DIV1;
  sConfig.IC1Filter = 15;
  sConfig.IC2Polarity = TIM_ICPOLARITY_RISING;
  sConfig.IC2Selection = TIM_ICSELECTION_DIRECTTI;
  sConfig.IC2Prescaler = TIM_ICPSC_DIV1;
  sConfig.IC2Filter = 15;
  if (HAL_TIM_Encoder_Init(&htim2, &sConfig) != HAL_OK)
  {
    Error_Handler();
  }
  sMasterConfig.MasterOutputTrigger = TIM_TRGO_RESET;
  sMasterConfig.MasterSlaveMode = TIM_MASTERSLAVEMODE_DISABLE;
  if (HAL_TIMEx_MasterConfigSynchronization(&htim2, &sMasterConfig) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN TIM2_Init 2 */

  /* USER CODE END TIM2_Init 2 */

}

/**
  * @brief USART1 Initialization Function
  * @param None
  * @retval None
  */
static void MX_USART1_UART_Init(void)
{

  /* USER CODE BEGIN USART1_Init 0 */

  /* USER CODE END USART1_Init 0 */

  /* USER CODE BEGIN USART1_Init 1 */

  /* USER CODE END USART1_Init 1 */
  huart1.Instance = USART1;
  huart1.Init.BaudRate = 115200;
  huart1.Init.WordLength = UART_WORDLENGTH_8B;
  huart1.Init.StopBits = UART_STOPBITS_1;
  huart1.Init.Parity = UART_PARITY_NONE;
  huart1.Init.Mode = UART_MODE_TX_RX;
  huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
  huart1.Init.OverSampling = UART_OVERSAMPLING_16;
  if (HAL_UART_Init(&huart1) != HAL_OK)
  {
    Error_Handler();
  }
  /* USER CODE BEGIN USART1_Init 2 */

  /* USER CODE END USART1_Init 2 */

}

/**
  * @brief GPIO Initialization Function
  * @param None
  * @retval None
  */
static void MX_GPIO_Init(void)
{
  GPIO_InitTypeDef GPIO_InitStruct = {0};
  /* USER CODE BEGIN MX_GPIO_Init_1 */

  /* USER CODE END MX_GPIO_Init_1 */

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOD_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOC, GPIO_PIN_13, GPIO_PIN_RESET);

  /*Configure GPIO pin : PC13 */
  GPIO_InitStruct.Pin = GPIO_PIN_13;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);

  /*Configure GPIO pin : PB8 */
  GPIO_InitStruct.Pin = GPIO_PIN_8;
  GPIO_InitStruct.Mode = GPIO_MODE_INPUT;
  GPIO_InitStruct.Pull = GPIO_PULLUP;
  HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);

  /* USER CODE BEGIN MX_GPIO_Init_2 */

  /* USER CODE END MX_GPIO_Init_2 */
}

/* USER CODE BEGIN 4 */
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {
	if(huart->Instance == USART1) {

		if(rx_buffer[0] == 0xFF) {
			game_state.player_x = rx_buffer[1];

			game_state.enemies[0].x = rx_buffer[2];
			game_state.enemies[0].y = rx_buffer[3];

			game_state.enemies[1].x = rx_buffer[4];
			game_state.enemies[1].y = rx_buffer[5];

			game_state.enemies[2].x = rx_buffer[6];
			game_state.enemies[2].y = rx_buffer[7];

			game_state.enemies[3].x = rx_buffer[8];
			game_state.enemies[3].y = rx_buffer[9];

			game_state.enemies[4].x = rx_buffer[10];
			game_state.enemies[4].y = rx_buffer[11];

			game_state.bullet_flag = rx_buffer[12];

			game_state.bullets[0].x = rx_buffer[13];
			game_state.bullets[0].y = rx_buffer[14];

			game_state.bullets[1].x = rx_buffer[15];
			game_state.bullets[1].y = rx_buffer[16];

			game_state.bullets[2].x = rx_buffer[17];
			game_state.bullets[2].y = rx_buffer[18];

			new_data = 1;
		}

		HAL_UART_Receive_IT(&huart1, rx_buffer, 19);
	}
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
