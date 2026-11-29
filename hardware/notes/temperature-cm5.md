# rp1_adc shows 56 °C

## Question

`sensors` shows 56 °C for `rp1_adc`. Is it normal?

## Answer

Yes.

- `rp1_adc` is the sensor inside the ADC of RP1, the south bridge of the
  CM5 ("one internal temperature sensor", `rp1-peripherals.pdf`). It is
  not the CPU.
- The CPU is `cpu_thermal`.
- The CM5 works from -20 °C to +85 °C. The BCM2712 lowers its clock to
  stay below 85 °C (`cm5-datasheet.pdf`, section 4.4).
- RP1 sits next to the SoC and gets its heat. The uConsole is a closed
  case without a fan.

Watch `cpu_thermal` under load: 80-85 °C is the limit. To see if the
clock was lowered since boot:

```sh
vcgencmd get_throttled    # 0x0: never
```
