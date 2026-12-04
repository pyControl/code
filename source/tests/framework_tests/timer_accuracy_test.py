# Software timer accuracy test. Runs on a pyboard with no additional hardware.
#
# Each trial waits for a framework tick, waits a random 0-999 us, then sets a
# timer with set_timer or timed_goto_state and measures with pyb.micros() how
# long the timer takes to be processed. Trials alternate between the timer
# correction, using the breakout class's timer_accuracy_threshold_us, and
# legacy scheduling, so one run gives a before/after comparison. See
# timer_accuracy_test.txt.
#
# Expected behaviour: at the end of the run the log shows the timing error
# (measured minus requested interval) for each condition. With legacy scheduling
# the mean error is negative (timers fire early by up to 1 ms). With the
# correction the mean error should be within ~50 us of zero, and the range
# about -500 to +500 us, which is the limit set by the 1 ms framework tick.

import os
import sys
import gc
import pyb

import pyControl.framework as fw
import pyControl.hardware as hw
from pyControl.utility import *
from devices import Breakout_1_2, Hub_H7

# Threshold of the breakout class for this MCU, None if there is no calibrated value.
machine = os.uname().machine
if "STM32F405" in machine:
    board_threshold_us = Breakout_1_2.timer_accuracy_threshold_us
elif "HUB" in machine.upper():  # "pyControl H743 Hub with STM32H743" or "PYCONTROL_HUB ..."
    board_threshold_us = Hub_H7.timer_accuracy_threshold_us
else:
    board_threshold_us = None

# States and events.

states = ["waiting", "timing"]

events = ["start_trial", "timer_end"]

initial_state = "waiting"

# Variables.

v.n_trials = 2000
# Requested intervals (ms), used in turn. Intervals of a few ms or less also
# measure the framework's processing after the state change that set the timer.
v.intervals = [10]
v.threshold_us = None  # Threshold for corrected trials, None: use the board's value.
v.print_trials = False  # Print one line per trial for offline analysis.

# Trial conditions, cycled through in turn. Correction off trials use legacy scheduling.

kinds = ("set_timer", "timed_goto_state")
threshold_us = None  # Set at run start.
corrections = None
trial = 0
t_start = 0
since_tick = 0
timing_trial = False  # True while a trial's timer is running.
stats = {}  # {(kind, correction): [n, sum, sum_sq, min, max]}


def trial_conditions(i):
    correction = corrections[i % len(corrections)]
    i //= len(corrections)
    kind = kinds[i % len(kinds)]
    i //= len(kinds)
    interval = v.intervals[i % len(v.intervals)]
    return kind, correction, interval


def run_start():
    global threshold_us, corrections
    threshold_us = board_threshold_us if v.threshold_us is None else v.threshold_us
    corrections = (False, True) if threshold_us is not None else (False,)
    print("timer_accuracy machine={}".format(machine))
    print("timer_accuracy micropython={}".format(sys.implementation.version))
    print("timer_accuracy threshold_us={}".format(threshold_us))
    if threshold_us is None:
        print("timer_accuracy No threshold set for this board, testing legacy scheduling only.")
    if v.print_trials:
        print("timer_accuracy trial columns: kind,correction,interval_ms,us_since_tick,error_us")


def record(kind, correction, interval, error_us):
    s = stats.setdefault((kind, correction), [0, 0, 0, error_us, error_us])
    s[0] += 1
    s[1] += error_us
    s[2] += error_us * error_us
    s[3] = min(s[3], error_us)
    s[4] = max(s[4], error_us)
    if v.print_trials:
        print("trial,{},{},{},{},{}".format(kind, int(correction), interval, since_tick, error_us))


def print_summary():
    for correction in corrections:
        for kind in kinds:
            n, total, total_sq, lo, hi = stats[(kind, correction)]
            mean = total / n
            sd = (total_sq / n - mean * mean) ** 0.5
            print(
                "timer_accuracy {} correction={} n={} mean={:.0f} sd={:.0f} min={} max={} (us)".format(
                    kind, "on" if correction else "off", n, mean, sd, lo, hi
                )
            )
    # Raising the threshold by 1 us lowers the mean error by about 1 us (a 1 ms
    # tick added to 1/1000 fewer trials), so the zero-mean threshold is about the
    # tested threshold plus the corrected mean error. Without a threshold, use
    # 1000 + the legacy mean error as a first estimate, then set it and re-run.
    correction = corrections[-1]
    n = sum(stats[(kind, correction)][0] for kind in kinds)
    mean = sum(stats[(kind, correction)][1] for kind in kinds) / n
    suggested = threshold_us + mean if correction else 1000 + mean
    print("timer_accuracy suggested threshold_us={:.0f}".format(suggested))


# State behaviour functions.


def waiting(event):
    if event == "entry":
        if trial >= v.n_trials:
            print_summary()
            stop_framework()
        else:
            gc.collect()  # Avoid garbage collection during the timed interval.
            set_timer("start_trial", 4, output_event=False)
    elif event == "start_trial":
        pyb.udelay(pyb.rng() % 1000)  # Random phase relative to the framework tick.
        goto_state("timing")


def timing(event):
    global t_start, since_tick, timing_trial
    if event == "entry":
        kind, correction, interval = trial_conditions(trial)
        hw.timer_accuracy_threshold_us = threshold_us if correction else None
        since_tick = pyb.elapsed_micros(fw._last_tick_us)
        t_start = pyb.micros()
        timing_trial = True
        if kind == "set_timer":
            set_timer("timer_end", interval, output_event=False)
        else:
            timed_goto_state("waiting", interval)
        hw.timer_accuracy_threshold_us = threshold_us
    elif event == "timer_end":
        end_trial()
        goto_state("waiting")
    elif event == "exit" and timing_trial:  # Exit due to timed_goto_state.
        end_trial()


def end_trial():
    global trial, timing_trial
    duration_us = pyb.elapsed_micros(t_start)
    timing_trial = False
    kind, correction, interval = trial_conditions(trial)
    record(kind, correction, interval, duration_us - interval * 1000)
    trial += 1
