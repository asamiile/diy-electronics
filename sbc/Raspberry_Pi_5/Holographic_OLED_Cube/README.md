# Holographic OLED Cube

[English](README.md) | [日本語](README.ja.md)

## Overview

A small display whose image appears to float inside a 25.4 mm clear beam-splitter cube. A 1.27-inch RGB OLED sits directly below the cube, facing up, and the 45° half-mirror surface inside the cube reflects its image. Generative Art works played on a Raspberry Pi 5 are exhibited as light floating inside a transparent cube.

## Features

- Exhibition of Generative Art works floating inside the cube
- Correction of the mirror flip caused by the reflection, applied in rendering
- Playback of [py5-media-art](https://github.com/asamiile/py5-media-art) works exported at 128×96 (porting the works is outside this project)
- Playback starts automatically at power-on and cycles through several works

## Bill of Materials

### Control

| Part                                             | Quantity | Role / Notes                                                                                                          |
| ------------------------------------------------ | -------- | --------------------------------------------------------------------------------------------------------------------- |
| [Raspberry Pi 5 (16GB)](https://amzn.to/4sqqta4) | 1        | Rendering and playback of the works, and SPI output. Same model as [Vision AI Camera](../Vision_AI_Camera/README.md). |
| microSD card                                     | 1        | Raspberry Pi OS.                                                                                                      |

### Input / Output

| Part                                                                                                                                                     | Quantity | Role / Notes                                                                                     |
| -------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------ |
| [Waveshare 1.27inch RGB OLED Module](https://jp.robotshop.com/products/waveshare-127-rgb-oled-display-module-12896-resolution-262k-colors-spi-interface) | 1        | 128×96, 262K colors, SSD1351, SPI. Display area 25.708×19.28 mm. Includes a GH1.25 7-pin cable.  |
| [Beam-splitter cube (VORCOOL, 25.4 mm, 50:50)](https://link.amazon/B081buR6B)                                                                            | 1        | Optical part that reflects the image so it appears to float. The base is designed for this size. |

### Power

| Part                                                                                          | Quantity | Role / Notes                                            |
| --------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------- |
| [Raspberry Pi 27W USB-C Power Supply](https://www.raspberrypi.com/products/27w-power-supply/) | 1        | Powers the Pi. The OLED is powered from the Pi's 3.3 V. |

### Prototyping / Wiring

| Part                                    | Quantity        | Role / Notes                                                                                               |
| --------------------------------------- | --------------- | ---------------------------------------------------------------------------------------------------------- |
| GH1.25 7-pin cable (included with OLED) | 1               | Connects the OLED to the Pi GPIO. Female jumper ends.                                                      |
| Jumper wires (female-female, 10–20 cm)  | Spare (7 wires) | Extension used only if the included cable does not reach the Pi. Keep the total length within about 30 cm. |

### Case / Installation

| Part                                                                                 | Quantity | Role / Notes                                                                                                      |
| ------------------------------------------------------------------------------------ | -------- | ----------------------------------------------------------------------------------------------------------------- |
| Base (3D printed, body and lid)                                                      | 1 set    | Print the STL files in [cad/](cad/) in black matte PLA. Holds the OLED and the cube, and also blocks stray light. |
| [M2×8 pan-head machine screws (e.g. TRUSCO B05-0208)](https://link.amazon/B0h28SZKg) | 4        | Fix the OLED to the posts of the base.                                                                            |
| [M2 hex nuts (4 mm across flats, 1.6 mm thick)](https://link.amazon/B0giz8iEE)       | 4        | Sit in the hex pockets on the underside of the base and take the screws.                                          |

## Development

### Phases

| Phase | Goal                               | Done when                                                                                                           |
| ----- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| 1     | Drive the OLED from Raspberry Pi 5 | A test image and an animation appear on the OLED.                                                                   |
| 2     | Build the cube optics              | The image floats inside the cube in the correct orientation and the background shows through.                       |
| 3     | Build the exhibition player        | Playback starts automatically at power-on and runs continuously while switching between works in the chosen format. |

### Phase 1: OLED display

Connect the OLED to the Raspberry Pi 5 over SPI and confirm that Python can draw to it.

#### Specification

- **Library**: use `luma.oled`, which supports the SSD1351. It sends Pillow images directly and accepts a 128×96 resolution.
- **GPIO**: `RPi.GPIO` does not work as-is on the Pi 5, so use the compatible `rpi-lgpio` package. This also applies when trying the Waveshare samples.
- **Supply voltage**: power the module from 3.3 V. The Waveshare Wiki requires the supply and logic voltages to match, and the Pi GPIO is 3.3 V.

**Wiring**

Check the pin numbers against the Raspberry Pi pin table in the Waveshare Wiki before connecting.

| OLED | Raspberry Pi 5 GPIO | Physical pin |
| ---- | ------------------- | ------------ |
| VCC  | 3.3 V               | 1            |
| GND  | GND                 | 6            |
| DIN  | GPIO 10 (SPI0 MOSI) | 19           |
| CLK  | GPIO 11 (SPI0 SCLK) | 23           |
| CS   | GPIO 8 (SPI0 CE0)   | 24           |
| DC   | GPIO 25             | 22           |
| RST  | GPIO 27             | 13           |

**Open questions**

| Item      | How to decide                                                                                                                                                                |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SPI clock | One frame is 128×96×16 bit ≈ 197 kbit, so 60 FPS needs about 12 Mbit/s. The target FPS is set per work, so start at 16 MHz and use the highest value without display errors. |

#### Hardware Development

1. With the Pi powered off, connect the OLED according to the wiring table.
2. Confirm that VCC is on 3.3 V (pin 1) before powering the Pi.

#### Software Development

1. Prepare the OS following the [Raspberry Pi setup guide (Japanese)](../../../docs/raspberry-pi-setup.ja.md).
2. Enable SPI with `sudo raspi-config` and confirm that `/dev/spidev0.0` exists with `ls /dev/spidev*`.
3. Create a virtual environment and install `luma.oled` and `rpi-lgpio`.

   ```bash
   python3 -m venv ~/oled-cube-env
   source ~/oled-cube-env/bin/activate
   pip install luma.oled rpi-lgpio
   ```

4. Initialize the `luma.oled` `ssd1351` device with `width=128, height=96` and display a test image (border, text, and color bars).

#### Test

- The test image appears without missing areas or color shifts.
- The red, green, and blue color bars are in the correct order (check whether the BGR setting is needed).

### Phase 2: Cube optics

Place the beam-splitter cube on the OLED and arrange it so the image appears to float inside the cube.

#### Specification

- **Layout**: the OLED faces up with the cube directly above it. Orient the cube so the half-mirror surface faces the viewer.
- **Background**: render a black background. Black OLED pixels are off, so black areas look transparent.
- **Flip**: a single reflection flips the image vertically or horizontally, so correct the flip in rendering.
- **Base**: 3D print the two parts, body and lid, in black matte PLA. Do not use glossy filament, which reflects light. The dimensions come from the Waveshare DXF drawing, and [cad/base.py](cad/base.py) generates the STL files.
  - **Body** ([base_body.stl](cad/base_body.stl), 46.8×33.6×11.4 mm): fixes the OLED to four posts with M2×8 machine screws and nuts. The nuts sit in hex pockets on the underside, so they do not turn when tightened. It leaves 6 mm of space for the parts on the back of the PCB, and the cable exits through a notch in the rear wall.
  - **Lid** ([base_lid.stl](cad/base_lid.stl), 51.2×38.0×6.0 mm): fits over the body. A cube pocket (25.7 mm square, 3 mm deep) directly above the display area lets the cube rest on the OLED glass. The area around the pocket covers the panel edges and the PCB, replacing light-blocking material. The STL is exported upside down in print orientation, so no supports are needed.
  - **Orientation**: put the FPC side (lower edge) of the PCB toward the viewer, so the long side of the display area (128 px) is horizontal for the viewer.
  - **Display area position**: center the cube on the display area. The display area (25.708 mm wide) is about 0.3 mm wider than the cube (25.4 mm), so less than one pixel at the left and right edges is hidden by the lid.

![Exploded view of the base](diagrams/base.png)

**Open questions**

| Item                 | How to decide                                                                                                                                                                                                                                  |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Flip direction       | View a test image (text and arrows) through the cube and decide whether to flip vertically or horizontally.                                                                                                                                    |
| Extra light blocking | Check through the cube whether reflections around the OLED remain with the base alone, and decide whether to add flocked paper.                                                                                                                |
| Lid height           | The gap between the lid and the glass is designed as 0.1 mm. If the real thickness differs from the drawing (3.3 mm overall), change `GLASS_ABOVE_PCB` in `base.py` and export the STL files again. For a cube of another size, change `CUBE`. |

#### Hardware Development

1. 3D print the body and lid STL files in [cad/](cad/).
2. Put M2 nuts into the hex pockets on the underside of the body, place the OLED display surface up on the posts, and tighten the M2×8 screws from above. Route the cable through the rear notch.
3. Fit the lid, place the cube in the pocket, and turn the half-mirror surface toward the viewer.
4. Check through the cube for reflections around the OLED.

#### Software Development

1. Display a test image with text and arrows and check its orientation through the cube.
2. Apply the chosen flip at the last rendering step, just before sending the frame to the OLED.

#### Test

- Text reads in the correct orientation through the cube.
- The scene behind the cube shows through the black background areas.

### Phase 3: Exhibition player

Play work files exported in the chosen format, so the exhibition starts just by powering on and keeps running. Porting and exporting the works are not part of this phase.

#### Specification

- **Playback method**: play pre-exported frames. This keeps per-work rendering off the Pi, so one player can play every work.
- **Output stage**: keep the output stage that sends frames to the OLED (including the Phase 2 flip correction) in a separate module from file loading.
- **Frame rate**: play each work at its specified FPS. Measure loading time and transfer time separately and record the actual values.
- **Playlist**: list the works and their display times in a configuration file and play them in order, so the exhibited works can change without code changes.
- **Autostart**: start the player at boot as a systemd service, so the exhibition can start without a keyboard or monitor.

**Work format**

| Item        | Format                                                                                     |
| ----------- | ------------------------------------------------------------------------------------------ |
| Resolution  | 128×96 px (the whole OLED display area).                                                   |
| Color       | 24-bit RGB. The player converts it to the OLED's 16-bit format (RGB565).                   |
| Background  | Black (#000000). Black pixels are off and look transparent, so draw only glowing elements. |
| Orientation | Export without flipping. The player applies the flip correction.                           |
| Frame rate  | Specified per work. The upper limit depends on the SPI clock chosen in Phase 1.            |
| Loop        | Export so the last frame connects naturally to the first.                                  |

**Open questions**

| Item                       | How to decide                                                                                                                                                                                   |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| File format                | Compare PNG sequences (lossless, readable with Pillow) and MP4 (smaller files) by loading speed and microSD space.                                                                              |
| How to specify FPS         | After choosing the file format, decide whether to write it in a configuration file in each work folder or use the video metadata.                                                               |
| Power-loss protection      | Exhibitions are often ended by unplugging the power without shutting down. Try a read-only file system (OverlayFS) and shutting down with the Pi 5 power button before unplugging, then decide. |
| Burn-in prevention         | OLED pixels burn in when the same area stays lit for a long time. Check how unevenly each work lights the panel and decide display time, rest time, and brightness.                             |
| Continuous-run test length | Decide the running time for one expected exhibition day and run the device continuously for that long.                                                                                          |

#### Hardware Development

None.

#### Software Development

1. Export a test frame sequence (such as moving shapes) in the work format.
2. Implement a player that loads a work file and plays it at the specified FPS.
3. Implement the output stage, which applies the flip correction and transfers frames, as a module separate from loading.
4. Add a debug display of loading time, transfer time, and FPS.
5. Add playback of several works in order, following the playlist in the configuration file.
6. Create a systemd unit for the player and enable it at boot.
7. Apply the chosen power-loss protection and burn-in prevention.

#### Test

- The test frame sequence loops at the specified FPS without missing areas or color shifts.
- Record the measured FPS together with the file format and SPI clock.
- After power-on, playback starts without any operation, and the works in the playlist switch at the configured times.
- The device keeps running without stalling for the chosen test length.
- After unplugging the power during playback, playback starts normally on the next boot.

## References

- [Alexandre Devaux's build (X)](https://x.com/AlexandreDevaux/status/2130691862273179933)
- [Waveshare 1.27inch RGB OLED Module product page](https://www.waveshare.com/1.27inch-rgb-oled-module.htm)
- [Waveshare Wiki: 1.27inch RGB OLED Module](https://www.waveshare.com/wiki/1.27inch_RGB_OLED_Module)
- [luma.oled](https://github.com/rm-hull/luma.oled)
- [py5-media-art](https://github.com/asamiile/py5-media-art)
- [Raspberry Pi setup guide (Japanese)](../../../docs/raspberry-pi-setup.ja.md)

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Support

If you find this helpful, consider supporting the work:

[![BuyMeACoffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/asamiile)

## Author

[Asami.K](https://asami.tokyo/)
