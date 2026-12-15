# ECE 445 Multi-Robot Testbed

This folder contains the generalized Request for Approval for a heterogeneous
multi-robot localization and communication testbed.

## Current document

- `ECE_445_RFA_Heterogeneous_Multi_Robot_Testbed.docx`: revised RFA for course
  review.
- `tools/generalize_rfa.py`: reproducibly applies the revision to the original
  attached draft while preserving its Word styles and page setup.

## Scope of the revision

The project is now application-neutral. It evaluates three robots operating in
a known but reconfigurable indoor obstacle field. The measurable core is:

- onboard localization from LiDAR, vision, UWB, wheel odometry, IMU, and ToF;
- Wi-Fi exchange of timestamped pose, task state, and health information;
- waypoint navigation, obstacle response, constrained-aisle coordination, and
  parameterized rendezvous;
- staged relative-pose control with calibrated motor deadband and static-friction
  compensation inside a verified obstacle-free approach region;
- independent overhead ground truth used only for evaluation; and
- local safe-stop behavior for unexpected obstacles, stale messages,
  communication timeout, or invalid localization.

The original solar-installation workflow is no longer part of the requirements.
Data centers, warehouses, and construction sites are examples of possible use
cases rather than commitments to a specific product.

## Before submission

The team still needs to fill in XP Liu's NetID, the final responsibilities for
Yuxiang Xing and Sahil Jain, exact component part numbers, available test area,
and any required course approval related to company support or later IP terms.
