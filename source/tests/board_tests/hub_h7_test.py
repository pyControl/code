# Connect the pyControl Hub H7 to its power supply and attach a breakout
# tester to each RJ45 port in turn. The onboard LEDs and each group of port
# signals should cycle every 500 ms. DAC 1/2 are tested with port 1/6 DIO_C
# because they share the A4/A5 pins.

from pyControl.utility import *
from devices import Hub_H7, Digital_output

board = Hub_H7()
ports = (
    board.port_1,
    board.port_2,
    board.port_3,
    board.port_4,
    board.port_5,
    board.port_6,
    board.port_7,
    board.port_8,
    board.port_9,
    board.port_10,
    board.port_11,
)


def make_outputs(attribute, inverted=False):
    return tuple(
        Digital_output(getattr(port, attribute), inverted=inverted)
        for port in ports
        if getattr(port, attribute) is not None
    )


onboard_leds = (
    board.led_red,
    board.led_yellow,
    board.led_green,
    board.led_blue,
)
dio_a_outputs = make_outputs("DIO_A", inverted=True)
dio_b_outputs = make_outputs("DIO_B", inverted=True)
dio_c_outputs = make_outputs("DIO_C", inverted=True)
pow_a_outputs = make_outputs("POW_A")
pow_b_outputs = make_outputs("POW_B")
pow_c_outputs = make_outputs("POW_C")
bnc_outputs = (Digital_output(board.BNC_1), Digital_output(board.BNC_2))

states = ["onboard", "DIO_A", "DIO_B", "DIO_C", "POW_A", "POW_B", "POW_C", "BNC"]
events = []
initial_state = "onboard"

v.state_duration = 500 * ms


def cycle_outputs(event, outputs, next_state):
    if event == "entry":
        for output in outputs:
            output.on()
        timed_goto_state(next_state, v.state_duration)
    elif event == "exit":
        for output in outputs:
            output.off()


def onboard(event):
    cycle_outputs(event, onboard_leds, "DIO_A")


def DIO_A(event):
    cycle_outputs(event, dio_a_outputs, "DIO_B")


def DIO_B(event):
    cycle_outputs(event, dio_b_outputs, "DIO_C")


def DIO_C(event):
    cycle_outputs(event, dio_c_outputs, "POW_A")


def POW_A(event):
    cycle_outputs(event, pow_a_outputs, "POW_B")


def POW_B(event):
    cycle_outputs(event, pow_b_outputs, "POW_C")


def POW_C(event):
    cycle_outputs(event, pow_c_outputs, "BNC")


def BNC(event):
    cycle_outputs(event, bnc_outputs, "onboard")
