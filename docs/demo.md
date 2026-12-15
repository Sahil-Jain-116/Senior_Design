# Reproduce the two-car demo

[Project overview](../README.md) · [System design and test results](system-and-validation.md)

## Start with the recorded build

The [December 3 handoff](https://github.com/UILPX/ECE445/blob/f9da6fe393328955f0bdb3ef978d4d265f86e602/integrated_robot/DEMO_HANDOFF.md) identifies the firmware, software versions, sensor configuration and field observations for this build. For the current working checkout, use the `UILPX` branch. Keep `integrated_robot/` and `simulator/` side by side so the station can import the planner.

## Run the host tests

The team used Python 3.12 on Windows. From PowerShell with repository access:

```powershell
git clone --branch UILPX https://github.com/UILPX/ECE445.git
Set-Location ECE445/integrated_robot
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -q
```

For the exact software captured in the December 3 handoff, run `git checkout 3e7cab7017a7` in the clone before setting up the environment. The handoff records 167 offline tests and a separate C++ wheel-loop regression. [Host tests](https://github.com/UILPX/ECE445/tree/UILPX/integrated_robot/tests) · [Simulator and experiments](https://github.com/UILPX/ECE445/blob/UILPX/simulator/README.md)

## Run with hardware

On the prepared demo laptop, join the robot network and open **ECE445 Convoy**. From a fresh checkout, complete the setup above and launch the dashboard from `integrated_robot/`:

```powershell
.\.venv\Scripts\pythonw.exe launch_dashboard.pyw
```

Check the board addresses, camera feed, sensor freshness and selected follower against the [field procedure](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/DEMO_HANDOFF.md) before enabling motion. The handoff includes gamepad controls, stop behavior, field tuning and the remaining docking test. For a presentation without the hardware, use the [faculty handout (PDF)](https://github.com/UILPX/ECE445/blob/UILPX/integrated_robot/ECE445_Team55_Faculty_Handout.pdf) and [measured results](system-and-validation.md#test-results).
