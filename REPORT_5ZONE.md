# 5-Zone HVAC System Technical Analysis Report

## 1. Maximum Capacity of Cooling and Heating Coils
The HVAC system is autosized based on design conditions for the building's location. According to the EnergyPlus sizing report (`eplusout.eio`), the maximum design capacities are:

| Component | Design Capacity (Watts) |
|-----------|-------------------------|
| **Main Cooling Coil (High Speed)** | 35,866.59 W (~35.9 kW) |
| **Main Cooling Coil (Low Speed)** | 11,954.33 W (~11.9 kW) |
| **Main Heating Coil (Electric)** | 12,959.07 W (~12.9 kW) |
| **Zone 1 Reheat Coil** | 4,918.47 W |
| **Zone 2 Reheat Coil** | 2,029.03 W |
| **Zone 3 Reheat Coil** | 4,766.36 W |
| **Zone 4 Reheat Coil** | 2,029.03 W |
| **Zone 5 Reheat Coil** | 2,937.20 W |
| **Total Reheat Capacity** | **16,680.08 W (~16.7 kW)** |

---

## 2. Heating Coil Usage: Main Coil vs. Reheat Coil
In this simulation environment, both the main heating coil and the individual zone coils are **Electric**.
*   **Reheat Coils:** These are the primary source of heating. They provide localized heat to the air entering each zone to maintain specific setpoints.
*   **Main Heating Coil:** This coil is located in the central air handling unit. Its primary role is to ensure that the mixed air temperature (supply air) does not drop too low (e.g., during extreme winter cold) before it reaches the zones.
*   **Finding:** Analysis shows that the **Reheat Coils** account for the vast majority of heating energy consumption (approx. 87% of heating kWh), while the Main Heating coil only engages during extreme cold to protect the supply air minimum threshold.

---

## 3. HVAC Components and Their Practical Use
- **Supply Fan (Variable Volume):** The "lungs" of the system. It varies the airflow volume to meet the cooling/heating demands of the zones, improving energy efficiency compared to constant-volume fans.
- **DX Cooling Coil (Two Speed):** The central cooling source. The two-speed design allows for efficient operation at part-load (low speed) and maximum power (high speed) when needed.
- **Main Heating Coil (Electric):** Provides central pre-heating of the air stream.
- **Reheat Coils (Electric, 5 Units):** Located in the VAV boxes for each zone. They provide "trim" heating to allow zones to maintain different temperatures simultaneously.
- **VAV Terminal Units (Dampers):** Controls the volume of air delivered to each specific zone.
- **Economizer (Outdoor Air Mixer):** A control strategy that uses outdoor air for cooling when the temperature is lower than the return air, saving compressor energy.
- **Basin Heater:** An electric heater used to prevent freezing in the evaporative condenser basin during winter.

---

## 4. HVAC Power Demand Calculation
The **Facility Total HVAC Electricity Demand Rate** (W) is calculated as the sum of all electrical components within the HVAC system.
$$\text{HVAC Power} = P_{\text{Fan}} + P_{\text{CoolingCoil}} + P_{\text{MainHeating}} + \sum P_{\text{ReheatZone}} + P_{\text{CondenserPump}} + P_{\text{BasinHeater}}$$

### Mathematical Verification from Simulation Logs (Step 1, Jan 1st):
- **Fan Power:** 87.04 W
- **Main Heating Rate:** 748.89 W
- **Reheat Sum Rate:** 0.00 W
- **Basin Heater Rate:** 2,210.00 W
- **Total Calculated:** **3,045.93 W**
- **Reported Demand Rate:** **3,045.93 W**
*The mathematical sum of components matches the reported demand rate perfectly.*

---

## 5. Maximum Capacity of HVAC
The total theoretical thermal capacity of the system is the sum of its independent cooling and heating potentials:
- **Max Cooling Capacity:** **35,866.59 W**
- **Max Heating Capacity:** **29,639.15 W** (Main Heat + Sum of Reheat)

---

## 6. Maximum HVAC Power (Electrical)
The maximum electrical power demand observed during the 1-year New York simulation was **19,823.75 W (19.82 kW)**.
This peak occurs during the winter (January) when the system is pushed to maximum heating setpoints (23.25°C), forcing the Reheat coils, Main Heating coil, and Basin heater to operate at high loads simultaneously.

---

## 7. Control Loop Operation (VAV with Reheat)
The system uses a **Variable Air Volume (VAV)** strategy with individual zone reheat:
1.  **Supply Air Control:** A `Warmest-Zone` manager monitors all zones and sets the supply air temperature (SAT) between **12°C and 18°C**. It picks the warmest temperature that can still satisfy the zone with the highest cooling load.
2.  **Cooling Operation:** When a zone gets too warm, the VAV damper opens toward 100%. If the air is at 12°C, the volume of air alone handles the load.
3.  **Heating Operation:** When a zone is too cold, the damper closes to its **minimum fraction (10%)** to ensure fresh air ventilation, and the **Electric Reheat Coil** turns on to heat that small volume of air to the level needed to warm the room.
4.  **Example Data:** In July, the fan operates at high speed (~1100W) to move large volumes of 12°C air. In January, the fan drops to low speed (~87W) because volumes are minimized, and energy is instead spent on the reheat coils.

---

## 8. Available Control Actions
The environment provides **10 independent continuous control variables**:
- **Zone 1-5 Heating Setpoints:** Range [12.0°C - 23.25°C]
- **Zone 1-5 Cooling Setpoints:** Range [23.25°C - 30.0°C]

**Verification of Individual Control:**
It is confirmed that each zone has its own independent thermostat actuators. The system can provide heating to one zone (e.g., a North-facing room) while simultaneously cooling another (e.g., a South-facing room with high solar gain), demonstrating true individual zone control capability.
