---
title: Spaceship Interface
thumbnail: /commonplace/media/spaceship-thumb.webp
summary: "One pushbutton switches three LEDs between a steady green light and a pair of alternating reds."
type: note
topics: [arduino]
added: 2026-12-02
---

```{=html}
<p>One pushbutton switches three LEDs between a steady green light and a pair of alternating reds.</p>
<figure class="bench-film"><video controls playsinline preload="none" width="800" height="600" aria-label="Spaceship Interface demonstration" poster="/commonplace/media/spaceship-wiring.webp"><source src="/commonplace/media/spaceship-interface.mp4" type="video/mp4"></video></figure>
<p>When I let go of the button, a resistor holds the input at ground and the green LED stays on. Pressing the button connects the input to 5 volts. The Arduino then turns off green and takes turns lighting the two reds. At half a second per red light, a full second passes before the same light flashes again.</p>
<details class="bench-details"><summary>Electrical engineering</summary><p><strong>What the input measures.</strong> Pin 2 senses voltage and draws very little current. An open switch alone would leave that pin floating, so the 10 kΩ pull-down gives it a path to ground. Closing the switch connects the pin to the 5 V rail. The pull-down then carries about 5 V / 10 kΩ = 0.5 mA. The digital input reads this high voltage as a 1.</p><p><strong>What sets the LED current.</strong> Pins 3, 4, and 5 drive the LEDs. Each LED has its own 220 Ω series resistor. When an output goes high, the diode takes its forward voltage and the remaining voltage appears across the resistor. The approximate current is <i>I</i> = (<i>V</i><sub>pin</sub> − <i>V</i><sub>F</sub>) / 220 Ω. The button resistor sets the input state. These resistors set the light output by limiting current.</p><p><strong>What sets the blink rate.</strong> One cycle includes both red lights. At 100 ms per light, a given LED repeats every 200 ms, or 5 Hz. At 500 ms per light it repeats at 1 Hz. The sketch reads the button once per loop, so releasing it during a delay can leave the red sequence running until the current cycle finishes.</p><p class="bench-sources"><a href="https://docs.arduino.cc/built-in-examples/digital/Button/">Arduino button circuit</a> · <a href="https://docs.arduino.cc/language-reference/en/variables/constants/inputOutputPullup/">Digital input modes</a></p></details>
<div class="bench-gallery"><figure><img src="/commonplace/media/spaceship-wiring.webp" alt="A pushbutton sits to the left of a green LED and two red LEDs. Jumper wires run back to the UNO." loading="lazy"><figcaption>Each LED has its own resistor to limit the current.</figcaption></figure><figure><img src="/commonplace/media/spaceship-idle.webp" alt="The green LED is lit beside the button. Both red LEDs are off." loading="lazy"><figcaption>Pin 2 reads the button. Pins 3, 4, and 5 drive the lights.</figcaption></figure></div>
<details class="bench-details"><summary>Film captions</summary><ol><li>Button released. Green stays on.</li><li>Button held down. The two reds alternate.</li><li>100 ms per red LED</li><li>500 ms per red LED</li></ol></details>
<details class="bench-details"><summary>Arduino C++ sketch</summary><p>Scott Fitzgerald wrote this example for Arduino with a 250 ms delay. I tried 100 ms and 500 ms in the video.</p><p><a href="/commonplace/media/p02_SpaceshipInterface.ino" download="p02_SpaceshipInterface.ino">Download the .ino file</a></p><pre tabindex="0"><code><span class="cm">/*</span>
<span class="cm">  Arduino Starter Kit example</span>
<span class="cm">  Project 2 - Spaceship Interface</span>

<span class="cm">  This sketch is written to accompany Project 2 in the Arduino Starter Kit</span>

<span class="cm">  Parts required:</span>
<span class="cm">  - one green LED</span>
<span class="cm">  - two red LEDs</span>
<span class="cm">  - pushbutton</span>
<span class="cm">  - 10 kilohm resistor</span>
<span class="cm">  - three 220 ohm resistors</span>

<span class="cm">  created 13 Sep 2012</span>
<span class="cm">  by Scott Fitzgerald</span>

<span class="cm">  https://store.arduino.cc/genuino-starter-kit</span>

<span class="cm">  This example code is part of the public domain.</span>
<span class="cm">*/</span>

<span class="c1">// Create a global variable to hold the state of the switch. This variable is</span>
<span class="c1">// persistent throughout the program. Whenever you refer to switchState, you’re</span>
<span class="c1">// talking about the number it holds</span>
<span class="kt">int</span><span class="w"> </span><span class="n">switchstate</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="mi">0</span><span class="p">;</span>

<span class="kt">void</span><span class="w"> </span><span class="nf">setup</span><span class="p">()</span><span class="w"> </span><span class="p">{</span>
<span class="w">  </span><span class="c1">// declare the LED pins as outputs</span>
<span class="w">  </span><span class="n">pinMode</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">OUTPUT</span><span class="p">);</span>
<span class="w">  </span><span class="n">pinMode</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">OUTPUT</span><span class="p">);</span>
<span class="w">  </span><span class="n">pinMode</span><span class="p">(</span><span class="mi">5</span><span class="p">,</span><span class="w"> </span><span class="n">OUTPUT</span><span class="p">);</span>

<span class="w">  </span><span class="c1">// declare the switch pin as an input</span>
<span class="w">  </span><span class="n">pinMode</span><span class="p">(</span><span class="mi">2</span><span class="p">,</span><span class="w"> </span><span class="n">INPUT</span><span class="p">);</span>
<span class="p">}</span>

<span class="kt">void</span><span class="w"> </span><span class="nf">loop</span><span class="p">()</span><span class="w"> </span><span class="p">{</span>

<span class="w">  </span><span class="c1">// read the value of the switch</span>
<span class="w">  </span><span class="c1">// digitalRead() checks to see if there is voltage on the pin or not</span>
<span class="w">  </span><span class="n">switchstate</span><span class="w"> </span><span class="o">=</span><span class="w"> </span><span class="n">digitalRead</span><span class="p">(</span><span class="mi">2</span><span class="p">);</span>

<span class="w">  </span><span class="c1">// if the button is not pressed turn on the green LED and off the red LEDs</span>
<span class="w">  </span><span class="k">if</span><span class="w"> </span><span class="p">(</span><span class="n">switchstate</span><span class="w"> </span><span class="o">==</span><span class="w"> </span><span class="n">LOW</span><span class="p">)</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span><span class="w">  </span><span class="c1">// turn the green LED on pin 3 on</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span><span class="w">   </span><span class="c1">// turn the red LED on pin 4 off</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">5</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span><span class="w">   </span><span class="c1">// turn the red LED on pin 5 off</span>
<span class="w">  </span><span class="p">}</span>
<span class="w">  </span><span class="c1">// this else is part of the above if() statement.</span>
<span class="w">  </span><span class="c1">// if the switch is not LOW (the button is pressed) turn off the green LED and</span>
<span class="w">  </span><span class="c1">// blink alternatively the red LEDs</span>
<span class="w">  </span><span class="k">else</span><span class="w"> </span><span class="p">{</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">3</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span><span class="w">   </span><span class="c1">// turn the green LED on pin 3 off</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span><span class="w">   </span><span class="c1">// turn the red LED on pin 4 off</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">5</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span><span class="w">  </span><span class="c1">// turn the red LED on pin 5 on</span>
<span class="w">    </span><span class="c1">// wait for a quarter second before changing the light</span>
<span class="w">    </span><span class="n">delay</span><span class="p">(</span><span class="mi">250</span><span class="p">);</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">4</span><span class="p">,</span><span class="w"> </span><span class="n">HIGH</span><span class="p">);</span><span class="w">  </span><span class="c1">// turn the red LED on pin 4 on</span>
<span class="w">    </span><span class="n">digitalWrite</span><span class="p">(</span><span class="mi">5</span><span class="p">,</span><span class="w"> </span><span class="n">LOW</span><span class="p">);</span><span class="w">   </span><span class="c1">// turn the red LED on pin 5 off</span>
<span class="w">    </span><span class="c1">// wait for a quarter second before changing the light</span>
<span class="w">    </span><span class="n">delay</span><span class="p">(</span><span class="mi">250</span><span class="p">);</span>
<span class="w">  </span><span class="p">}</span>
<span class="p">}</span>
</code></pre></details>
<p class="bench-sources"><a href="https://github.com/arduino/arduino-examples/blob/50b66a3ce1e4e5e69cd96d3af5ca41a3383b311a/examples/10.StarterKit_BasicKit/p02_SpaceshipInterface/p02_SpaceshipInterface.ino">Arduino’s original C++ sketch</a> · <a href="https://docs.arduino.cc/resources/datasheets/K000007_R4-datasheet.pdf#page=6">R4 project guide</a></p>
```
