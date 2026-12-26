# M5Stamp Fly Follow Mode and Camera Extension

[English](README.md) | [Japanese](README.ja.md)

## Overview

Adds a follow mode and a camera to an M5Stamp Fly v1.1 and Atom JoyStick setup.

## Features

- Follow mode: keep a fixed distance from what is in front (a person or a wall) with the front ToF sensor
- Follow-mode toggle: switch with an Atom JoyStick button (added in phase 3)
- Altitude and position hold: hold altitude with the pressure sensor and the bottom ToF sensor, and position with the optical-flow sensor
- Manual priority: moving a stick returns manual control at once
- Inspection camera: watch the video live in a browser on a phone or PC, and save stills to a microSD card
- Simulator checks: check the follow behavior in the simulator before flying the real drone

### Out of scope

- Outdoor flight, GPS, or long range
- AI person detection or recognition (the drone does not tell a person from a wall)
- Following sideways or by turning (follow works forward and back only)
- A smartphone app (all control is from the Atom JoyStick)
- Flying by the video alone (FPV). Fly by line of sight, and use the video to check the inspection

### Development environment

- Windows 11

## Architecture

```mermaid
flowchart LR
    JOY["Atom JoyStick<br/>(AtomS3R)"] -- "ESP-NOW<br/>manual flight, follow-mode toggle, kill" --> FC["M5Stamp Fly v1.1<br/>ESP32-S3<br/>distance hold with front ToF"]
    FC -- "Grove 5V<br/>power only" --> CAM["XIAO ESP32S3 Sense<br/>inspection camera"]
    CAM -- "Wi-Fi<br/>MJPEG video" --> VIEW["Phone or PC<br/>browser"]
    FC -- "Wi-Fi telemetry" --> PC["PC<br/>logs, tuning"]
```

| Layer             | Device              | Role                                                                                       |
| ----------------- | ------------------- | ------------------------------------------------------------------------------------------ |
| Flight control    | M5Stamp Fly v1.1    | Hold attitude, altitude, and position; hold distance with the front ToF (`tof_follow` app) |
| Controller        | Atom JoyStick       | Physical sticks for manual flight, follow-mode toggle and display, emergency stop          |
| Inspection camera | XIAO ESP32S3 Sense  | Stream video over Wi-Fi and save stills to a microSD card; runs apart from the drone       |
| Viewer            | Phone or PC browser | Watch the inspection video                                                                 |

### Follow control

| Input              | Error                               | Output target                               |
| ------------------ | ----------------------------------- | ------------------------------------------- |
| Front ToF distance | Difference from the target distance | Forward and back velocity (in `-Pos HOLD-`) |

Current settings of the `tof_follow` app:

| Setting             | Value                                                                                              |
| ------------------- | -------------------------------------------------------------------------------------------------- |
| Target distance     | 1.0 m                                                                                              |
| Minimum distance    | 0.5 m (closer than this, it does not move forward and backs away)                                  |
| Speed limit         | 0.3 m/s                                                                                            |
| Deadband            | ±0.05 m (prevents oscillation)                                                                     |
| Gain                | 0.8/s (speed per meter of error)                                                                   |
| Lost-target check   | Farther than 2.5 m, a measurement error, or no update for 0.2 s or more                            |
| Sudden-change check | A change of 0.3 m or more in one reading (a person stepped aside and the ToF read the wall behind) |
| Resuming follow     | Steady readings for 1 s                                                                            |

- The drone does not tell a person from a wall. On a lost target or a sudden change, it hovers in place
- Priority: emergency stop > manual sticks > follow mode. Moving a stick stops follow, which does not resume until `-Pos HOLD-` is entered again
- To inspect a wall, hold the distance from the wall in follow mode and move sideways with the sticks. There is no upward distance sensor, so the drone cannot hold a distance from the ceiling

## Bill of Materials

| Part                                                                                    | Quantity | Role / Notes                                                                                                                            |
| --------------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| [M5Stamp Fly v1.1 (K138-V11)](https://link.amazon/B08fEUBrB)                            | 1        | The drone. About 27.6 g, 320 mAh battery, about 4 min flight. Front and bottom ToF sensors (VL53L3)                                     |
| [Atom JoyStick](https://link.amazon/B01ZRaFbh)                                          | 1        | Physical controller (AtomS3R + STM32)                                                                                                   |
| [XIAO ESP32S3 Sense](https://link.amazon/B0gBKLuE7)                                     | 1        | AI camera that streams video over Wi-Fi                                                                                                 |
| microSD card                                                                            | 1        | Stores stills taken with the XIAO ESP32S3 Sense                                                                                         |
| [Grove - Universal 4 Pin Buckled 5cm Cable (5 PCs Pack)](https://link.amazon/B00Grt336) | 1        | Supplies 5 V from the Stamp Fly's red Grove port to the XIAO. The XIAO has no Grove connector, so cut one end and solder it to the XIAO |
| 3D-printed mount                                                                        | 1        | Holds the XIAO. See [the mount design in phase 5](#phase-5-camera-mount-and-inspection-flight)                                          |

### Spares

| Part                                                                                                                                              | Quantity  | Role / Notes                    |
| ------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | ------------------------------- |
| [StampFly Accessory Kit (Motors + Propellers)](https://shop.m5stack.com/products/stampfly-accessory-kit-motors-propellers?variant=45727275680001) | As needed | Replacement parts for the drone |
| BETAFPV 1S 320mAh                                                                                                                                 | As needed | Spare battery                   |

## Development

### Phases

| Phase                                                                                | Goal                                                                                               | Done when                                                                        |
| ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| [1. Kit setup and test flight](#phase-1-kit-setup-and-test-flight)                   | Pair the Atom JoyStick and fly the stock Stamp Fly                                                 | Stable hover with altitude hold                                                  |
| [2. Follow mode in the simulator](#phase-2-follow-mode-in-the-simulator)             | Build the follow app (`tof_follow`) and check its behavior against a virtual wall in the simulator | All four scenario tests PASS                                                     |
| [3. Follow mode on the drone](#phase-3-follow-mode-on-the-drone)                     | Toggle follow mode with an Atom JoyStick button and hold distance on the drone                     | Holds a set distance from a hand or wall; a stick returns manual control at once |
| [4. Inspection camera on the bench](#phase-4-inspection-camera-on-the-bench)         | View the XIAO ESP32S3 Sense video in a browser and check interference with the control link        | Video is viewable, and the Atom JoyStick stays responsive while streaming        |
| [5. Camera mount and inspection flight](#phase-5-camera-mount-and-inspection-flight) | Fly with the camera mounted and watch the inspection video                                         | Stable hover with the camera; inspection works while watching the video          |

### Safety

- Fly in a clear room with a net or soft floor
- Wear eye protection
- Start with low follow gains and low speed limits
- Keep the controller in your hand even during follow mode

### Phase 1: Kit setup and test flight

1. Set up the kit as described in the document below, and run a test flight.
   - [StampFly & Atom JoyStick firmware flashing and usage tutorial](https://docs.m5stack.com/en/guide/stampfly/firmware)

### Phase 2: Follow mode in the simulator

1.  Install [StampFly Ecosystem](https://github.com/M5Fly-kanazawa/stampfly_ecosystem#installation).
2.  Run the following in a Command Prompt to activate the development environment.

    ```
    setup_env.bat
    ```

3.  Follow [Try the Simulator First!](https://github.com/M5Fly-kanazawa/stampfly_ecosystem#try-the-simulator-first) and check the following in the simulator
    - The controller input reaches the PC
    - Raise the throttle slowly to take off and hover
    - Move forward, back, left, and right, and check that the drone moves the way the stick is pushed
    - Land
4.  Follow [Fly the Real Drone](https://github.com/M5Fly-kanazawa/stampfly_ecosystem#fly-the-real-drone) to flash the firmware, then pair the drone and the controller
5.  Fly the drone and check that it hovers
    - Press the controller's left button twice to select `-Pos HOLD-`.
    - Press down the throttle stick to arm (the propellers start to spin).
    - Push the throttle up a little to take off. Release the stick and the drone hovers in place.
    - Push the throttle down to land. After touchdown, press down the stick to disarm.
6.  Clone the follow app
    - Repository: [https://github.com/asamiile/stampfly_ecosystem/tree/tof-follow](https://github.com/asamiile/stampfly_ecosystem/tree/tof-follow)

    ```
    git clone https://github.com/asamiile/stampfly_ecosystem.git
    cd stampfly_ecosystem
    git checkout tof-follow
    ```

7.  Build the app.

    ```
    setup_env.bat
    sf app build tof_follow
    ```

8.  Test in the simulator

    ```
    # Distance hold: close in on a wall 1.5 m away to 1.0 m, then follow it as it moves away
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_hold.scn --duration 26000000

    # Minimum distance: when the wall closes in fast, back away so it never gets nearer than 0.5 m
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_min_distance.scn --duration 34000000

    # Lost target: when the wall disappears or the distance jumps, hover in place
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_target_lost.scn --duration 49000000

    # Manual priority: moving a stick stops follow; entering POS_HOLD again resumes it
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_pilot_override.scn --duration 29000000
    ```

### Phase 3: Follow mode on the drone

1.  In the controller firmware (`firmware/controller/`), find a free button for the follow-mode toggle and how to add the mode to the ESP-NOW data, then decide
2.  Add the following to the controller firmware
    - The follow-mode toggle button
    - AtomS3R screen display (the current mode, MANUAL / FOLLOW, and the front ToF distance)
3.  Add the following to the `tof_follow` app
    - Run the follow logic according to the mode received from the controller
    - If the link to the controller drops, leave follow mode and hover
    - Start with low follow gains and speed limits
4.  Connect the Atom JoyStick over USB and flash the controller firmware

    ```
    setup_env.bat
    sf build controller
    sf flash controller
    ```

5.  Connect the drone over USB and flash the app. After the restart, keep the drone still until gyro calibration finishes

    ```
    sf app build tof_follow
    sf app flash tof_follow
    ```

6.  Set the controller back to `Comm: ESP-NOW` from the menu. If it does not connect, pair again as in phase 2 step 4
7.  Remove the propellers, press the button, and check that the AtomS3R screen switches between MANUAL and FOLLOW
8.  Hold the drone by hand, point it at a wall, a person, and a hand, and use the distance on the screen to find how far the front ToF reads steadily. Revise the target distance from the result
9.  Fit the propellers, hover in `-Pos HOLD-` in front of a wall, switch to follow mode, and test the following
    - Distance hold: holds the set distance from the wall without oscillating
    - Fore-aft follow: with a palm held in front of the drone and moved slowly forward and back, the drone moves forward and back, keeping the distance to the hand
    - Minimum distance: with a hand moved slowly toward the drone, it stops at the minimum distance and comes no closer
    - Lost target: with the hand moved aside, the drone hovers
    - Manual priority: moving a stick during follow returns manual control at once
    - Emergency stop: pressing the kill input stops the motors at once
10. Raise the gains step by step, repeating steps 5 to 9

### Phase 4: Inspection camera on the bench

1.  Check that the camera board and the external antenna are firmly attached to the XIAO ESP32S3 Sense. Also check the model of the camera sensor on the board (an OV5640, OV3660, or OV2640, depending on the shipping date)
2.  Insert the microSD card
3.  Connect the XIAO to the PC over USB (not to the Stamp Fly yet), and flash the [CameraWebServer example](https://github.com/espressif/arduino-esp32/tree/master/libraries/ESP32/examples/Camera/CameraWebServer) with these settings
    - Set the camera sensor model to match the one that arrived
    - Start with a resolution of QVGA to VGA and a frame rate around 10 fps, to limit the effect on the control link
    - Put the Wi-Fi channel far from the ESP-NOW link between the drone and the Atom JoyStick (for example, ESP-NOW on channel 1 and the XIAO on channel 11), because both use the 2.4 GHz band
4.  Watch the video in a browser, and check that it plays at the set frame rate without dropouts
5.  Add saving stills to the microSD card, and check that the browser button saves a high-resolution still
6.  Pick a Wi-Fi mode from these two by comparing range and delay. The video should reach the far side of the flying room
    - The XIAO runs as an access point and the phone connects directly
    - The XIAO joins an existing router
7.  Unplug the XIAO's USB, and confirm with a multimeter that the Stamp Fly's red Grove port is 5 V
    - From now on, always unplug the Grove cable before connecting the XIAO to a PC over USB. The XIAO's 5V pin is tied to USB 5V, so powering it from both sides can backfeed
8.  Cut one end of a 5 cm Grove cable and solder it straight to the XIAO's pads as below. The XIAO takes power only and runs apart from the drone, so leave the signal wires (G13, G15) unconnected and insulate them

    | XIAO ESP32S3 Sense | M5Stamp Fly v1.1 (red Grove port) |
    | ------------------ | --------------------------------- |
    | 5V                 | 5V                                |
    | GND                | GND                               |

9.  With the propellers removed or the motors unable to spin, plug the other end into the Stamp Fly's red Grove port
10. Test the following
    - Power: turning on the Stamp Fly starts the XIAO, and the video shows in the browser. Record the current draw (about 140 mA average and 350 mA peak expected)
    - Interference: operating the Atom JoyStick while streaming causes no lag or dropouts. If it lags, revisit the channel, resolution, and frame rate, and repeat
    - Heat: streaming for about twice the flight time does not stop or reboot the XIAO
11. Record the final frame rate, delay, range, and current draw

### Phase 5: Camera mount and inspection flight

1.  Get a spare battery if needed, since flights become frequent from here
2.  Measure the frame, the mounting points, and the module sizes with calipers. Photograph the drone from the top, side, and front
3.  Design a simple tray or clip around these rules, and print it in PETG or PLA on the Bambu Lab P1S. Expect several versions
    - Keep the center of gravity in the middle. A front-heavy drone drifts forward all the time, so if the camera faces forward, put the XIAO behind the center
    - Do not block the sensors. Keep the mount, cables, and antenna out of the fields of view so the bottom ToF and optical-flow sensors see the floor and the front ToF sees forward
    - Leave at least 5 mm between the mount and each propeller disc. A large flat area under a propeller blocks the downwash and reduces thrust
    - Aim for a few grams for the mount itself. Use 0.8 to 1.2 mm walls, ribs instead of solid plates, and holes to cut mass
    - Put a small rubber or TPU damper, or foam tape, between the mount and the camera to reduce image blur and IMU noise
    - To inspect high places, make the camera angle adjustable from level to tilted up (about 0 to 30°), for example with interchangeable wedges
    - Keep the battery, USB port, power switch, and microSD card reachable without removing the mount
    - Press the XIAO's camera board down with the mount so vibration cannot pop it off
    - Tape the external antenna to the mount so the propellers cannot catch it
    - Attach with a clip or band without glue at first, so you can try several designs. Do not drill the PCB frame
4.  Weigh the full payload (mount, XIAO, antenna, cable) on a scale
5.  Fit it to the drone and check that the center of gravity is in the middle
6.  Hover with the camera mounted, and check that it flies steadily with a flight time of at least 2 min. Record the weight, center of gravity, throttle, and flight time
    - If it cannot fly, lighten the mount or look for a lighter camera (the XIAO ESP32S3 Sense weight is not listed officially)
7.  Test the following
    - Sensor view: with the camera mounted, use `-Pos HOLD-` and follow mode, and the ToF and optical flow work normally
    - Video in flight: watching the video in a browser while hovering shows no dropouts, and the shake stays low enough for inspection. Adjust the camera angle so the inspected area sits near the image center
    - Interference in flight: flying while streaming causes no lag or dropouts in Atom JoyStick control
8.  Once steps 3 to 7 settle the shape, print it in ABS. ABS shrinks and warps, so check the fit after printing and repeat steps 6 to 7
9.  Hold the distance from a wall in follow mode, move sideways with the sticks, and check that the wall can be seen in the video

## References

- [M5Stamp Fly v1.1 (K138-V11)](https://docs.m5stack.com/en/products/sku/K138-V11)
- [StampFly v1.1 app guide](https://docs.m5stack.com/en/app/StampFly_v1.1)
- [Atom JoyStick](https://docs.m5stack.com/en/app/Atom%20JoyStick)
- [M5StampFly official firmware](https://github.com/M5Fly-kanazawa/M5StampFly)
- [stampfly_ecosystem](https://github.com/M5Fly-kanazawa/stampfly_ecosystem)
- [XIAO ESP32S3 Sense](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/)
- [XIAO ESP32S3 Sense camera usage](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/)
- [Arduino-ESP32 CameraWebServer example](https://github.com/espressif/arduino-esp32/tree/master/libraries/ESP32/examples/Camera/CameraWebServer)

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Support

If you find this helpful, consider supporting the work:

[![BuyMeACoffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/asamiile)

## Author

[Asami.K](https://asami.tokyo/)
