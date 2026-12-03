---
title: Chill-o-Meter
thumbnail: /commonplace/media/chill-thumb.webp
summary: "I used the warmth of my fingertip to light a row of three red LEDs."
type: note
topics: [arduino]
added: 2026-12-02
---

```{=html}
<p>I used the warmth of my fingertip to light a row of three red LEDs.</p>
<figure class="bench-film"><video controls playsinline preload="none" width="800" height="600" aria-label="Chill-o-Meter demonstration" poster="/commonplace/media/temperature-wiring.webp"><source src="/commonplace/media/chill-o-meter.mp4" type="video/mp4"></video></figure>
<p>My fingertip warms the little black sensor by conduction. As the chip warms, its output voltage rises. My sketch lights another red LED each time the chip warms two more degrees above the baseline I set. In the film the reading climbs from about 31.5 °C to 37 °C, where the third light comes on.</p>
<details class="bench-details"><summary>Electrical engineering</summary><p><strong>Where the voltage comes from.</strong> Inside the TMP36, two transistors carry equal currents through emitter areas that differ by a factor of ten. The difference between their base–emitter voltages is proportional to absolute temperature. The chip scales and offsets that difference to give 500 mV at 0 °C and another 10 mV per degree Celsius. A sensor at 37 °C therefore puts out about 0.870 V.</p><p><strong>What the Arduino can resolve.</strong> The sketch uses a nominal 5 V reference and a 10-bit analog-to-digital converter. One count spans 5 V / 1024 ≈ 4.88 mV, equivalent to about 0.49 °C at the TMP36. That is the step size of the displayed estimate. Absolute accuracy also depends on the sensor and the actual reference voltage.</p><p><strong>Why the third LED comes on.</strong> My saved sketch sets the baseline to 31 °C, giving thresholds of 33, 35, and 37 °C. Its conversion is <i>T</i> = 100 × (5 × count / 1024 − 0.5) in °C. A count of 178 gives 36.91 °C and two LEDs. The very next count, 179, gives 37.40 °C and all three. The chip warms gradually while the display changes in steps.</p><p class="bench-sources"><a href="https://www.analog.com/media/en/technical-documentation/data-sheets/tmp35_36_37.pdf#page=8">TMP36 datasheet, circuit and transfer function</a> · <a href="https://docs.arduino.cc/tutorials/uno-r4-wifi/adc-resolution/">UNO R4 analog resolution</a></p></details>
<div class="bench-gallery"><figure><img src="/commonplace/media/temperature-wiring.webp" alt="Three orange wires connect the UNO on the right to the rows of red LEDs on the breadboard." loading="lazy"><figcaption>One orange wire for each red LED.</figcaption></figure><figure><img src="/commonplace/media/temperature-sensor.webp" alt="A small black sensor sits below the LEDs beside two short green wires." loading="lazy"><figcaption>The black component below the LEDs is the TMP36.</figcaption></figure></div>
<details class="bench-details"><summary>Film captions</summary><ol><li>31.5 °C on the serial monitor</li><li>I’m holding my finger on the sensor.</li><li>The third LED comes on.</li><li>Now about 37 °C</li></ol></details>
<details class="bench-details"><summary>Arduino C++ sketch</summary><p>The R4 book calls this the Chill-o-Meter. Scott Fitzgerald’s sketch from the earlier kit is filed under Love-O-Meter. In that version the LEDs come on at 2, 4, and 6 °C above baseline.</p><p><a href="/commonplace/media/p03_LoveOMeter.ino" download="p03_LoveOMeter.ino">Download the .ino file</a></p><pre tabindex="0"><code><span class="cm">/*</span>
<span class="cm">  Arduino Starter Kit example</span>
<span class="cm">  Project 3 - Love-O-Meter</span>

<span class="cm">  This sketch is written to accompany Project 3 in the Arduino Starter Kit</span>

<span class="cm">  Parts required:</span>
<span class="cm">  - one TMP36 temperature sensor</span>
<span class="cm">  - three red LEDs</span>
<span class="cm">  - three 220 ohm resistors</span>

<span class="cm">  created 13 Sep 2012</span>
<span class="cm">  by Scott Fitzgerald</span>

<span class="cm">  https://store.arduino.cc/genuino-starter-kit</span>

<span class="cm">  This example code is part of the public domain.</span>
<span class="cm">*/</span>

<span class="c1">// named constant for the pin the sensor is connected to</span>
<span class="k">const</span><span class="w"> </span><span class="kt">int</span><span class="w"> </span><span class="n">sensorPin</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">A0</span><span class="p">;</span>
<span class="c1">// room temperature in Celsius</span>
<span class="k">const</span><span class="w"> </span><span class="kt">float</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="mf">20.0</span><span class="p">;</span>

<span class="kt">void</span><span class="w"> </span><span class="nf">setup</span><span class="p">()</span><span class="w"> </span><span class="p">{</span>
<span class="w">  </span><span class="c1">// open a serial connection to display values</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">begin</span><span class="p">(</span><span class="mi">9600</span><span class="p">);</span>
<span class="w">  </span><span class="c1">// set the LED pins as outputs</span>
<span class="w">  </span><span class="c1">// the for() loop saves some extra coding</span>
<span class="w">  </span><span class="k">for</span><span class="w"> </span><span class="p">(</span><span class="kt">int</span><span class="w"> </span><span class="n">pinNumber</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="mi">2</span><span class="p">;</span><span class="w"> </span><span class="n">pinNumber</span><span class="w"> </span><span class="o">&lt;</span><span class="w"> </span><span class="mi">5</span><span class="p">;</span><span class="w"> </span><span class="n">pinNumber</span><span class="o">++</span><span class="p">)</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">pinMode</span><span class="p">(</span><span class="n">pinNumber</span><span class="p">,</span><span class="w"> </span><span class="n">OUTPUT</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="n">pinNumber</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">  </span><span class="p">}</span>
<span class="p">}</span>

<span class="kt">void</span><span class="w"> </span><span class="nf">loop</span><span class="p">()</span><span class="w"> </span><span class="p">{</span>
<span class="w">  </span><span class="c1">// read the value on AnalogIn pin 0 and store it in a variable</span>
<span class="w">  </span><span class="kt">int</span><span class="w"> </span><span class="n">sensorVal</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">analogRead</span><span class="p">(</span><span class="n">sensorPin</span><span class="p">);</span>

<span class="w">  </span><span class="c1">// send the 10-bit sensor value out the serial port</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">print</span><span class="p">(</span><span class="s">"sensor Value: "</span><span class="p">);</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">print</span><span class="p">(</span><span class="n">sensorVal</span><span class="p">);</span>

<span class="w">  </span><span class="c1">// convert the ADC reading to voltage</span>
<span class="w">  </span><span class="kt">float</span><span class="w"> </span><span class="n">voltage</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="p">(</span><span class="n">sensorVal</span><span class="w"> </span><span class="o">/</span><span class="w"> </span><span class="mf">1024.0</span><span class="p">)</span><span class="w"> </span><span class="o">*</span><span class="w"> </span><span class="mf">5.0</span><span class="p">;</span>

<span class="w">  </span><span class="c1">// Send the voltage level out the Serial port</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">print</span><span class="p">(</span><span class="s">", Volts: "</span><span class="p">);</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">print</span><span class="p">(</span><span class="n">voltage</span><span class="p">);</span>

<span class="w">  </span><span class="c1">// convert the voltage to temperature in degrees C</span>
<span class="w">  </span><span class="c1">// the sensor changes 10 mV per degree</span>
<span class="w">  </span><span class="c1">// the datasheet says there's a 500 mV offset</span>
<span class="w">  </span><span class="c1">// ((voltage - 500 mV) times 100)</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">print</span><span class="p">(</span><span class="s">", degrees C: "</span><span class="p">);</span>
<span class="w">  </span><span class="kt">float</span><span class="w"> </span><span class="n">temperature</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="p">(</span><span class="n">voltage</span><span class="w"> </span><span class="o">-</span><span class="w"> </span><span class="mf">.5</span><span class="p">)</span><span class="w"> </span><span class="o">*</span><span class="w"> </span><span class="mi">100</span><span class="p">;</span>
<span class="w">  </span><span class="n">Serial</span><span class="p">.</span><span class="n">println</span><span class="p">(</span><span class="n">temperature</span><span class="p">);</span>

<span class="w">  </span><span class="c1">// if the current temperature is lower than the baseline turn off all LEDs</span>
<span class="w">  </span><span class="k">if</span><span class="w"> </span><span class="p">(</span><span class="n">temperature</span><span class="w"> </span><span class="o">&lt;</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="mi">2</span><span class="p">)</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">2</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">  </span><span class="p">}</span><span class="w">  </span><span class="c1">// if the temperature rises 2-4 degrees, turn an LED on</span>
<span class="w">  </span><span class="k">else</span><span class="w"> </span><span class="k">if</span><span class="w"> </span><span class="p">(</span><span class="n">temperature</span><span class="w"> </span><span class="o">&gt;=</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="mi">2</span><span class="w"> </span><span class="o">&amp;&amp;</span><span class="w"> </span><span class="n">temperature</span><span class="w"> </span><span class="o">&lt;</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="mi">4</span><span class="p">)</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">2</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">  </span><span class="p">}</span><span class="w">  </span><span class="c1">// if the temperature rises 4-6 degrees, turn a second LED on</span>
<span class="w">  </span><span class="k">else</span><span class="w"> </span><span class="k">if</span><span class="w"> </span><span class="p">(</span><span class="n">temperature</span><span class="w"> </span><span class="o">&gt;=</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="mi">4</span><span class="w"> </span><span class="o">&amp;&amp;</span><span class="w"> </span><span class="n">temperature</span><span class="w"> </span><span class="o">&lt;</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="mi">6</span><span class="p">)</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">2</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span>
<span class="w">  </span><span class="p">}</span><span class="w">  </span><span class="c1">// if the temperature rises more than 6 degrees, turn all LEDs on</span>
<span class="w">  </span><span class="k">else</span><span class="w"> </span><span class="k">if</span><span class="w"> </span><span class="p">(</span><span class="n">temperature</span><span class="w"> </span><span class="o">&gt;=</span><span class="w"> </span><span class="n">baselineTemp</span><span class="w"> </span><span class="o">+</span><span class="w"> </span><span class="mi">6</span><span class="p">)</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">2</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span>
<span class="w">  </span><span class="p">}</span>
<span class="w">  </span><span class="n">delay</span><span class="p">(</span><span class="mi">1</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></details>
<p class="bench-sources"><a href="https://github.com/arduino/arduino-examples/blob/50b66a3ce1e4e5e69cd96d3af5ca41a3383b311a/examples/10.StarterKit_BasicKit/p03_LoveOMeter/p03_LoveOMeter.ino">Arduino’s original C++ sketch</a> · <a href="https://docs.arduino.cc/resources/datasheets/K000007_R4-datasheet.pdf#page=6">R4 project guide</a> · <a href="https://www.analog.com/en/products/tmp36.html">TMP36 datasheet</a></p>
```
