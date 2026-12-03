import pyControl.hardware as hw
from pyControl.hardware import Port, I2CConnector, Digital_output

MCU = "stm32h743"


class Hub_H7:
    """Pin map and MCU resource configuration for the pyControl Hub H7.

    https://github.com/Karpova-Lab/pycontrol-hub-h7
    """

    available_timers = [2, 3, 5, 7, 8, 12, 13, 14, 15, 16, 17]  # Encoder-capable timers first.
    timer_accuracy_threshold_us = 570

    def __init__(self):
        hw.available_timers = list(self.available_timers)
        hw.timer_accuracy_threshold_us = self.timer_accuracy_threshold_us

        self.qwiic = I2CConnector(SCL="B10", SDA="B11", I2C=2)  # Shares the I2C-2 bus with port_1.

        self.port_1 = Port(DIO_A="B10", DIO_B="B11", DIO_C="A4", POW_A="C2", POW_B="C3", UART=3, I2C=2, DAC=1)
        # ENCODER = timer whose CH1/CH2 are DIO_A/DIO_B; use with Rotary_encoder(port=...).
        # Alternatives if that timer is needed elsewhere: port 2 -> timer 5, port 4 -> timer 8
        # (pass pin_a/pin_b/timer). Port 4's encoder pins are shared with UART6.
        self.port_2 = Port(DIO_A="A0", DIO_B="A1", POW_A="E5", POW_B="E6", POW_C="D3", ENCODER=2)
        self.port_3 = Port(DIO_A="B13", DIO_B="B12", POW_A="E1", POW_B="E4", POW_C="A7", UART=5)
        self.port_4 = Port(DIO_A="C6", DIO_B="C7", DIO_C="B14", POW_A="D0", POW_B="E0", UART=6, ENCODER=3)
        self.port_5 = Port(DIO_A="E8", DIO_B="E7", DIO_C="E9", POW_A="B7", POW_B="D5", UART=7)
        self.port_6 = Port(DIO_A="B8", DIO_B="B9", DIO_C="A5", POW_A="D6", POW_B="D7", I2C=1, DAC=2)
        self.port_7 = Port(DIO_A="B5", DIO_B="B4", DIO_C="B3", POW_A="D14", POW_B="D15")
        self.port_8 = Port(DIO_A="E14", DIO_B="E13", DIO_C="E12", POW_A="D9", POW_B="D10")
        self.port_9 = Port(DIO_A="A9", DIO_B="A10", DIO_C="A6", POW_A="B15", POW_B="D8", UART=1)
        self.port_10 = Port(DIO_A="A2", DIO_B="A3", DIO_C="D1", POW_A="E10", POW_B="E15", UART=2)
        self.port_11 = Port(DIO_A="C10", DIO_B="C11", DIO_C="B0", POW_A="C4", POW_B="C5", UART=4)

        # Keep the legacy raw-pin names; tasks can use the ready-made outputs below.
        self.LED_RED = "E11"
        self.LED_YELLOW = "C9"
        self.LED_GREEN = "E3"
        self.LED_BLUE = "D2"

        self.led_red = Digital_output(self.LED_RED, inverted=True)
        self.led_yellow = Digital_output(self.LED_YELLOW, inverted=True)
        self.led_green = Digital_output(self.LED_GREEN, inverted=True)
        self.led_blue = Digital_output(self.LED_BLUE, inverted=True)

        # Pulled up to 3.3 V; pressing a button pulls the pin low (falling event).
        self.BUTTON_A = self.BUTTON = "C13"
        self.BUTTON_B = "C12"
        self.BUTTON_C = "D4"
        self.BUTTON_D = "A15"

        self.BNC_1 = "C0"
        self.BNC_2 = "C1"

        self.DAC_1 = "A4"  # port_1 DIO_C
        self.DAC_2 = "A5"  # port_6 DIO_C
