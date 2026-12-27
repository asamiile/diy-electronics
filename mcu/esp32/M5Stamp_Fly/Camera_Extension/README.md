# M5Stamp Fly Camera Extension

[English](README.md) | [Japanese](README.ja.md)

## Overview

Adds a camera to an M5Stamp Fly v1.1 and Atom JoyStick setup, with a follow mode that keeps a fixed distance from the subject.

## Features

- Camera: watch the video from the onboard camera live in a browser on a phone or PC, and save stills to a microSD card
- Follow mode: while hovering in `-Pos HOLD-`, keep a fixed distance from the subject in front with the front ToF sensor, so the subject stays the same size and in focus
- Altitude and position hold: hold altitude with the pressure sensor and the bottom ToF sensor, and position with the optical-flow sensor
- Manual priority: moving a stick returns manual control at once
- Simulator checks: check the follow behavior in the simulator before flying the real drone

### Extended controls

| Situation                                                   | Stock Stamp Fly             | This project                                                                                             |
| ----------------------------------------------------------- | --------------------------- | -------------------------------------------------------------------------------------------------------- |
| Hovering in `-Pos HOLD-` with an object 0.3 to 1 m in front | Hovers in place             | Moves forward and back to keep 0.5 m from the object                                                     |
| The object comes closer than 0.3 m                          | Hovers in place             | Backs away until it is beyond 0.3 m, at once even when not following                                     |
| A stick is moved while following                            | Moves as the stick commands | Follow stops and the drone moves as the stick commands. Follow resumes 1 s after the sticks are released |

### Usage

1. Select `-Pos HOLD-`, arm, and take off
2. Fly with the sticks to the front of the subject (0.3 to 1 m). Follow does not run while a stick is moved
3. Release the sticks: follow starts 1 s later
4. To adjust the position, move with the sticks. Follow resumes 1 s after they are released

Do not change modes with the left button in flight. From `-Pos HOLD-`, a press selects `-Mnual ALT-`, where thrust can drop.

### Out of scope

- Outdoor flight, GPS, or long range
- AI person detection or recognition (the drone does not tell a person from a wall)
- Following sideways or by turning (follow works forward and back only)
- A smartphone app (all control is from the Atom JoyStick)
- Turning follow on and off with a controller button (the Atom JoyStick has no free button, and existing functions are not overwritten)
- Flying by the video alone (FPV). Fly by line of sight, and use the video to check the inspection

### Development environment

- Windows 11

## Architecture

```mermaid
flowchart LR
    JOY["Atom JoyStick<br/>(AtomS3R)"] -- "ESP-NOW<br/>manual flight, kill" --> FC["M5Stamp Fly v1.1<br/>ESP32-S3<br/>distance hold with front ToF"]
    FC -- "Grove 5V<br/>power only" --> CAM["XIAO ESP32S3 Sense<br/>inspection camera"]
    CAM -- "Wi-Fi<br/>MJPEG video" --> VIEW["Phone or PC<br/>browser"]
    FC -- "Wi-Fi telemetry" --> PC["PC<br/>logs, tuning"]
```

| Layer             | Device              | Role                                                                                       |
| ----------------- | ------------------- | ------------------------------------------------------------------------------------------ |
| Flight control    | M5Stamp Fly v1.1    | Hold attitude, altitude, and position; hold distance with the front ToF (`tof_follow` app) |
| Controller        | Atom JoyStick       | Physical sticks for manual flight, emergency stop                                          |
| Inspection camera | XIAO ESP32S3 Sense  | Stream video over Wi-Fi and save stills to a microSD card; runs apart from the drone       |
| Viewer            | Phone or PC browser | Watch the inspection video                                                                 |

### Follow control

| Input              | Error                               | Output target                               |
| ------------------ | ----------------------------------- | ------------------------------------------- |
| Front ToF distance | Difference from the target distance | Forward and back velocity (in `-Pos HOLD-`) |

Current settings of the `tof_follow` app:

| Setting             | Value                                                                                                                  |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Target distance     | 0.5 m                                                                                                                  |
| Minimum distance    | 0.3 m (closer than this, it does not move forward and backs away; even when not following, it backs away after 0.12 s) |
| Speed limit         | 0.3 m/s                                                                                                                |
| Deadband            | ±0.05 m (prevents oscillation)                                                                                         |
| Gain                | 0.8/s (speed per meter of error)                                                                                       |
| Lost-target check   | Farther than 1.0 m, a measurement error, or no update for 0.2 s or more                                                |
| Sudden-change check | A change of 0.3 m or more in one reading (a person stepped aside and the ToF read the wall behind)                     |
| Resuming follow     | Sticks centred and steady readings for 1 s                                                                             |

- The drone does not tell a person from a wall. On a lost target or a sudden change, it hovers in place
- The distance settings fit the range the front ToF reads reliably on the real drone (up to about 1.05 m with `tof.front.hist_merge` set to 1)
- Priority: emergency stop > manual sticks > follow mode
- To inspect a wall, hold the distance from the wall in follow mode and move sideways with the sticks. There is no upward distance sensor, so the drone cannot hold a distance from the ceiling

## Bill of Materials

| Part                                                                                    | Quantity | Role / Notes                                                                                                                            |
| --------------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| [M5Stamp Fly v1.1 (K138-V11)](https://link.amazon/B08fEUBrB)                            | 1        | The drone. About 27.6 g, 320 mAh battery, about 4 min flight. Front and bottom ToF sensors (VL53L3)                                     |
| [Atom JoyStick](https://link.amazon/B01ZRaFbh)                                          | 1        | Physical controller (AtomS3R + STM32)                                                                                                   |
| [XIAO ESP32S3 Sense](https://link.amazon/B0gBKLuE7)                                     | 1        | AI camera that streams video over Wi-Fi                                                                                                 |
| microSD card                                                                            | 1        | Stores stills taken with the XIAO ESP32S3 Sense                                                                                         |
| [Grove - Universal 4 Pin Buckled 5cm Cable (5 PCs Pack)](https://link.amazon/B00Grt336) | 1        | Supplies 5 V from the Stamp Fly's red Grove port to the XIAO. The XIAO has no Grove connector, so cut one end and solder it to the XIAO |
| 3D-printed mount                                                                        | 1        | Holds the XIAO. See [the mount design in phase 5](#phase-5-camera-mount-and-flight)                                                     |

### Spares

| Part                                                                                                                                              | Quantity  | Role / Notes                    |
| ------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | ------------------------------- |
| [StampFly Accessory Kit (Motors + Propellers)](https://shop.m5stack.com/products/stampfly-accessory-kit-motors-propellers?variant=45727275680001) | As needed | Replacement parts for the drone |
| BETAFPV 1S 320mAh                                                                                                                                 | As needed | Spare battery                   |

## Development

### Phases

| Phase                                                                              | Goal                                                                                               | Done when                                                                                        |
| ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| [1. Kit setup and test flight](#phase-1-kit-setup-and-test-flight)                 | Pair the Atom JoyStick and fly the stock Stamp Fly                                                 | Stable hover with altitude hold                                                                  |
| [2. Test follow mode in the simulator](#phase-2-test-follow-mode-in-the-simulator) | Build the follow app (`tof_follow`) and check its behavior against a virtual wall in the simulator | All four scenario tests PASS                                                                     |
| [3. Test follow mode on the drone](#phase-3-test-follow-mode-on-the-drone)         | Hold the distance to the object in front on the drone                                              | Holds 0.5 m from a board and follows it forward and back; a stick returns manual control at once |
| [4. Camera on the bench](#phase-4-camera-on-the-bench)                             | View the XIAO ESP32S3 Sense video in a browser and check interference with the control link        | Video is viewable, and the Atom JoyStick stays responsive while streaming                        |
| [5. Camera mount and flight](#phase-5-camera-mount-and-flight)                     | Fly with the camera mounted and watch the inspection video                                         | Stable hover with the camera; inspection works while watching the video                          |

### Safety

- Fly in a clear room with a net or soft floor
- Wear eye protection
- Keep the controller in your hand even during follow mode

### Phase 1: Kit setup and test flight

1. Set up the kit as described in the document below, and run a test flight.
   - [StampFly & Atom JoyStick firmware flashing and usage tutorial](https://docs.m5stack.com/en/guide/stampfly/firmware)

### Phase 2: Test follow mode in the simulator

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
    # Distance hold: close in on a wall 0.75 m away to 0.5 m, then follow it as it moves away
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_hold.scn --duration 26000000

    # Minimum distance: when the wall closes in fast, back away so it never gets nearer than 0.3 m
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_min_distance.scn --duration 38000000

    # Lost target: when the wall disappears or the distance jumps, hover in place. A jump closer than 0.3 m backs away at once
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_target_lost.scn --duration 53000000

    # Manual priority: moving a stick stops follow; it resumes 1 s after the sticks are centred
    sf app sils tof_follow firmware/apps/tof_follow/scenarios/tof_follow_pilot_override.scn --duration 38000000
    ```

### Phase 3: Test follow mode on the drone

1. Connect the drone to the PC over USB and flash the follow app. The drone restarts on its own when flashing finishes.

   ```
   cd stampfly_ecosystem
   git checkout tof-follow
   setup_env.bat
   sf app build tof_follow
   sf app flash tof_follow
   ```

2. Open the serial monitor and check the front ToF reading

   ```
   sf monitor
   sensor tof
   ```

   Output like the following appears. Change the distance between the drone and the object in front, and check that the value is read.

   ```
   tof  : 0.012 m  status=0 valid=yes     ← bottom ToF (distance to the floor)
   tof_f: 0.850 m  status=0               ← front ToF (distance to the object in front)
   ```

3. Connect the PC to the drone's access point to view logs
   - Open the serial monitor and change the drone's setting

   ```
   sf monitor
   wifi mode ap
   param save
   reboot
   ```

   - Connect the PC to the access point
     1. Unplug the drone's USB and power it from the battery.
     2. Click the Wi-Fi icon at the bottom right of the Windows taskbar to open the Wi-Fi list.
     3. Select the network named StampFly-XXXX and click Connect.
     4. When asked for a password, enter stampfly.
   - Fly the drone and check the log
     1. In the command prompt where setup_env.bat was run, run the following. Change the log name (`follow_test1`) each time so that logs are not overwritten

        ```
        sf log wifi -d 60 -o logs\follow_test1
        ```

     2. Once recording starts, take off in `-Pos HOLD-` in front of an object. Hover for 15 to 20 seconds, then land.
     3. After 60 seconds, the log is saved to logs\follow_test1.sflog.zip

4. Test the following with a fully charged battery.
   - Operation
     1. Hold a board (cardboard or similar) at the drone's height, and take off in `-Pos HOLD-` about 0.6 m from it.
     2. Do not touch the sticks after takeoff
     3. After moving a stick, release it and wait 1 s for follow to resume. Do not change modes with the left button in flight (passing through `-Mnual ALT-` can drop thrust)
   - Test items
     1. Distance hold: holds about 0.5 m from the board without rocking back and forth
     2. Fore-aft follow: with the board moved slowly away (about 10 cm per second), the drone moves forward; moved closer, it backs away
     3. Minimum distance: with the board brought to 0.3 m, the drone comes no closer and backs away
     4. Lost target: with the board moved aside, the drone hovers in place
     5. Manual priority: moving a stick during follow returns manual control at once
5. In the log, check follow start, target loss, and minimum distance in the `TofFollow` lines. If follow does not start, check the reason (sticks, front ToF reading, count of steady readings) in the `waiting:` lines

### Phase 4: Camera on the bench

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

### Phase 5: Camera mount and flight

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
