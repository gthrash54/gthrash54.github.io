---
title: Color Mixing Lamp
thumbnail: /commonplace/media/color-mixing-lamp-poster.webp
summary: "Three light sensors set the red, green, and blue channels of one LED."
type: note
topics: [arduino]
added: 2026-12-03
---

```{=html}
<p>Three light sensors set the red, green, and blue channels of one LED.</p>
<figure class="bench-film"><video controls playsinline preload="metadata" width="800" height="600" aria-label="Color Mixing Lamp demonstration" poster="/commonplace/media/color-mixing-lamp-poster.webp"><source src="/commonplace/media/color-mixing-lamp.mp4" type="video/mp4"></video></figure>
<p>I held a red gel and then a green one over the clear sensors on the breadboard. Each gel absorbs some wavelengths of the room light and lets others through. Each sensor measures how much light reaches it, and my code assigns that reading to one of the three tiny emitters inside the RGB LED. Their light adds together. Red and blue shining together, for example, can look magenta. The changes on camera are subtle, so I included the sensor readings in the film.</p>
<details class="bench-details"><summary>Electrical engineering</summary><p><strong>How the sensor sees a gel.</strong> Light absorbed in the phototransistor generates charge carriers, and transistor gain amplifies the resulting photocurrent. The current depends on the lamp spectrum, the gel’s transmission at each wavelength, and the sensor’s own wavelength sensitivity. Each input gives one combined reading. Moving a gel by hand also changes how much unfiltered light reaches the sensor around its edges.</p><p><strong>From current to a number.</strong> Current through the sensor’s load resistor produces the voltage at the analog input. <i>V</i> ≈ <i>I</i> × <i>R</i> while the transistor is in its active range. With the project’s nominal 10 kΩ load and a 5 V reference, the blue-channel count of 44 in the film corresponds to roughly 0.215 V, or 21.5 µA through the resistor. These are estimates from the recorded count.</p><p><strong>How the output makes a color.</strong> The sketch divides each 10-bit reading by four using integer arithmetic. Blue goes from 44 to 11 on the 0–255 output scale. Pin 11 drives blue by pulse-width modulation. It is high for about 11/255, or 4.3%, of each cycle. The series resistor limits the current during each pulse. The average current is approximately that on-current times 0.043. Pins 10 and 9 independently drive red and green. Your eye combines the light from all three emitters.</p><p class="bench-sources"><a href="https://www.onsemi.com/download/application-notes/pdf/an-3005-d.pdf">Phototransistor circuits</a> · <a href="https://docs.arduino.cc/tutorials/uno-r4-wifi/cheat-sheet/#pwm">UNO R4 PWM</a> · <a href="https://demoweb.physics.ucla.edu/content/color-mixing">Additive color mixing</a></p></details>
<details class="bench-details"><summary>Film captions</summary><ol><li>Color Mixing Lamp</li><li>Holding a red gel over the sensors.</li><li>Trying the green gel.</li><li>Raw readings and LED output in the serial monitor.</li><li>The three sensors control one RGB LED.</li></ol></details>
<details class="bench-details"><summary>How the sketch drives the LED</summary><pre><code>redValue = redSensorValue / 4;
greenValue = greenSensorValue / 4;
blueValue = blueSensorValue / 4;

analogWrite(redLEDPin, redValue);
analogWrite(greenLEDPin, greenValue);
analogWrite(blueLEDPin, blueValue);</code></pre></details>

```
