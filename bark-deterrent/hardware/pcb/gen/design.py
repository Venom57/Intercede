"""Single source of truth for the bark-deterrent carrier board.

Every part, its symbol, footprint, nets, schematic position and PCB position
lives here. make_schematic.py and make_pcb.py both read this file, so the
schematic and the board cannot drift apart.

PCB coordinates follow hardware/pcb/mechanical.json: mm, origin at the
board's bottom-left corner seen from the top, +y toward the top edge.
Rotation is in degrees, counter-clockwise seen from the top.
"""

from __future__ import annotations

from dataclasses import dataclass, field

BOARD_W = 80.0
BOARD_H = 90.0
CORNER_R = 3.0
HOLES = [(4.0, 4.0), (76.0, 4.0), (4.0, 86.0), (76.0, 86.0)]

# Dev board socket rows, pin 1 at the antenna end. Pin order, spacing and outline are from Lonely
# Binary's mechanical drawing "ESP32-S3 DevKitC-1 Gold Edition" v1.6 (2026-09-18):
# https://github.com/Lonely-Binary/cad/releases/tag/esp32-s3-gold-v1.6
ROW_J1_X = 46.57
ROW_J3_X = 69.43
PIN1_Y = 63.84  # the USB sockets end 1.1 mm inside the carrier's bottom edge

# Area under the dev board's antenna: no copper on either layer.
ANTENNA_KEEPOUT = (43.0, 65.2, 74.0, 90.0)  # x0, y0, x1, y1

R0805 = "Resistor_SMD:R_0805_2012Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
TERMINAL = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"


@dataclass
class Part:
    ref: str
    lib_id: str
    value: str
    footprint: str
    nets: dict[str, str]          # pin number -> net name ("" = no connect)
    sch: tuple[float, float, int]  # schematic x, y (mm), rotation
    pcb: tuple[float, float, float] | None  # board x, y, rotation (None = not on board)
    mpn: str = ""
    note: str = ""
    dnp: bool = False
    extra: dict[str, str] = field(default_factory=dict)


# DevKitC-1 header pinout, pin 1 at the antenna end (Espressif user guide).
J1_PINS = ["3V3", "3V3", "RST", "IO4", "IO5", "IO6", "IO7", "IO15", "IO16", "IO17", "IO18",
           "IO8", "IO3", "IO46", "IO9", "IO10", "IO11", "IO12", "IO13", "IO14", "5V", "GND"]
J3_PINS = ["GND", "TX", "RX", "IO1", "IO2", "IO42", "IO41", "IO40", "IO39", "IO38", "IO37",
           "IO36", "IO35", "IO0", "IO45", "IO48", "IO47", "IO21", "IO20", "IO19", "GND", "GND"]

DEV_NETS = {
    "3V3": "+3V3", "5V": "5V_DEV", "GND": "GND",
    "IO4": "GPIO4", "IO5": "GPIO5", "IO6": "GPIO6",
    "IO12": "GPIO12", "IO13": "GPIO13",
    "IO1": "GPIO1", "IO0": "GPIO0", "IO48": "GPIO48",
    "IO7": "GPIO7", "IO15": "GPIO15", "IO16": "GPIO16",
}


def _row(pins):
    return {str(i + 1): DEV_NETS.get(name, "") for i, name in enumerate(pins)}


PARTS: list[Part] = [
    # ---------------------------------------------------------------- power in
    Part("J1", "Connector:Barrel_Jack_MountingPin", "12V DC in", "Connector_BarrelJack:BarrelJack_CUI_PJ-063AH_Horizontal",
         {"1": "VIN_RAW", "2": "GND", "MP": "GND"}, (30.48, 45.72, 0), (14.0, 12.0, 0),
         mpn="CUI PJ-063AH", note="5.5/2.1 mm, centre positive"),
    Part("J2", "Connector:Screw_Terminal_01x02", "12V wired", TERMINAL,
         {"1": "VIN_RAW", "2": "GND"}, (30.48, 68.58, 180), (24.04, 5.1, 0),
         mpn="Phoenix 1715721 (MKDS 1,5/2-5,08)", note="alternative to J1 for a cable gland"),
    Part("F1", "Device:Polyfuse", "1.1A", "Fuse:Fuse_1812_4532Metric",
         {"1": "VIN_RAW", "2": "VIN_FUSED"}, (66.04, 43.18, 90), (12.0, 19.5, 0),
         mpn="Littelfuse 1812L110/33MR", note="1.1 A hold, 33 V"),
    Part("D1", "Diode:SS34", "SS34", "Diode_SMD:D_SMA",
         {"1": "VIN", "2": "VIN_FUSED"}, (99.06, 43.18, 180), (21.0, 19.5, 180),
         note="reverse-polarity protection"),
    Part("D2", "Diode:SMAJ24A", "SMAJ24A", "Diode_SMD:D_SMA",
         {"1": "VIN", "2": "GND"}, (71.12, 63.5, 270), (28.0, 19.5, 270),
         note="24 V unidirectional TVS; stays off if a 24 V adapter is plugged in by mistake"),
    Part("C1", "Device:C_Polarized", "100u 35V", "Capacitor_SMD:CP_Elec_8x10.5",
         {"1": "VIN", "2": "GND"}, (55.88, 119.38, 0), (38.5, 73.5, 90),
         mpn="Panasonic EEE-FK1V101P", note="bulk for the H-bridge"),
    Part("TP1", "Connector:TestPoint", "VIN", "TestPoint:TestPoint_Pad_D2.0mm",
         {"1": "VIN"}, (91.44, 66.04, 0), (4.0, 40.0, 0)),
    Part("TP3", "Connector:TestPoint", "GND", "TestPoint:TestPoint_Pad_D2.0mm",
         {"1": "GND"}, (101.6, 66.04, 0), (4.0, 50.0, 0)),

    # -------------------------------------------------------------- 5 V buck
    Part("U1", "Regulator_Switching:AP63205WU", "AP63205WU", "Package_TO_SOT_SMD:TSOT-23-6",
         {"1": "+5V", "2": "BUCK_EN", "3": "VIN", "4": "GND", "5": "BUCK_SW", "6": "BUCK_BST"},
         (200.66, 55.88, 0), (24.0, 38.0, 0), mpn="Diodes AP63205WU-7", note="2 A sync buck, fixed 5 V"),
    Part("C3", "Device:C", "10u 35V", C1206, {"1": "VIN", "2": "GND"}, (142.24, 60.96, 0), (24.0, 32.8, 0),
         note="X7R"),
    Part("C4", "Device:C", "100n", C0805, {"1": "VIN", "2": "GND"}, (157.48, 60.96, 0), (24.0, 35.2, 0)),
    Part("R1", "Device:R", "100k", R0805, {"1": "VIN", "2": "BUCK_EN"}, (172.72, 40.64, 0), (20.0, 38.0, 90),
         note="EN pull-up (auto start)"),
    Part("R2", "Device:R", "DNP", R0805, {"1": "BUCK_EN", "2": "GND"}, (172.72, 71.12, 0), (17.8, 38.0, 90),
         dnp=True, note="optional UVLO divider with R1"),
    Part("C5", "Device:C", "100n", C0805, {"1": "BUCK_BST", "2": "BUCK_SW"}, (231.14, 40.64, 90), (26.5, 42.6, 0),
         note="bootstrap"),
    Part("L1", "Device:L", "4.7u", "Inductor_SMD:L_Bourns_SRN6045TA",
         {"1": "BUCK_SW", "2": "+5V"}, (238.76, 55.88, 90), (30.0, 38.0, 0),
         mpn="Bourns SRN6045TA-4R7M", note="Isat >= 3 A"),
    Part("C6", "Device:C", "22u 16V", C1206, {"1": "+5V", "2": "GND"}, (254.0, 66.04, 0), (35.0, 37.0, 270), note="X7R"),
    Part("C7", "Device:C", "22u 16V", C1206, {"1": "+5V", "2": "GND"}, (266.7, 66.04, 0), (35.0, 32.0, 270), note="X7R"),
    Part("TP2", "Connector:TestPoint", "+5V", "TestPoint:TestPoint_Pad_D2.0mm",
         {"1": "+5V"}, (279.4, 63.5, 0), (4.0, 45.0, 0)),
    Part("D3", "Diode:SS34", "SS34", "Diode_SMD:D_SMA", {"1": "5V_DEV", "2": "+5V"}, (266.7, 40.64, 180), (40.5, 33.0, 90),
         note="stops the 5 V rail back-feeding a USB host"),

    # ------------------------------------------------------------ H-bridge
    Part("U2", "Driver_Motor:DRV8871DDA", "DRV8871DDA",
         "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias",
         {"1": "GND", "2": "GPIO13", "3": "GPIO12", "4": "BRIDGE_ILIM", "5": "VIN", "6": "BRIDGE_OUT1",
          "7": "GND", "8": "PIEZO_B", "9": "GND"},
         (66.04, 149.86, 0), (24.0, 70.0, 0), mpn="TI DRV8871DDAR"),
    Part("R5", "Device:R", "33k", R0805, {"1": "BRIDGE_ILIM", "2": "GND"}, (96.52, 167.64, 0), (17.0, 67.5, 180),
         note="I_trip about 1.9 A"),
    Part("R11", "Device:R", "10k", R0805, {"1": "GPIO12", "2": "GND"}, (38.1, 157.48, 0), (16.5, 70.0, 180),
         note="holds the bridge off while the ESP32 boots"),
    Part("R13", "Device:R", "10k", R0805, {"1": "GPIO13", "2": "GND"}, (25.4, 157.48, 0), (16.5, 72.5, 180),
         note="holds the bridge off while the ESP32 boots"),
    Part("C9", "Device:C", "100n 50V", C0805, {"1": "VIN", "2": "GND"}, (40.64, 119.38, 0), (30.2, 67.5, 90)),
    Part("C10", "Device:C", "10u 35V", C1206, {"1": "VIN", "2": "GND"}, (25.4, 119.38, 0), (32.8, 67.5, 90), note="X7R"),
    Part("R6", "Device:R", "22R 1W", "Resistor_SMD:R_2512_6332Metric",
         {"1": "BRIDGE_OUT1", "2": "PIEZO_A"}, (104.14, 132.08, 90), (24.0, 78.5, 0),
         note="limits piezo edge current"),
    Part("J3", "Connector:Screw_Terminal_01x02", "Transducer", TERMINAL,
         {"1": "PIEZO_A", "2": "PIEZO_B"}, (116.84, 147.32, 0), (15.62, 84.7, 180),
         mpn="Phoenix 1715721 (MKDS 1,5/2-5,08)", note="ultrasonic piezo"),

    # ------------------------------------------------------------- indicator
    Part("D4", "Diode:1N4148W", "1N4148W", "Diode_SMD:D_SOD-123", {"1": "LED_VDD", "2": "5V_DEV"},
         (160.02, 111.76, 180), (19.5, 60.0, 90), note="drops the LED supply to about 4 V so 3.3 V data is valid"),
    Part("C8", "Device:C", "100n", C0805, {"1": "LED_VDD", "2": "GND"}, (195.58, 121.92, 0), (30.5, 60.0, 90)),
    Part("D5", "LED:WS2812B", "WS2812B", "LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
         {"1": "LED_VDD", "2": "", "3": "GND", "4": "LED_DIN"}, (187.96, 149.86, 0), (25.0, 60.0, 0),
         note="mirrors the dev board's GPIO48 LED, under the lid light pipe"),
    Part("R4", "Device:R", "330R", R0805, {"1": "GPIO48", "2": "LED_DIN"}, (152.4, 149.86, 90), (25.0, 54.5, 0)),

    # ------------------------------------------------------------- VIN sense
    Part("R7", "Device:R", "100k", R0805, {"1": "VIN", "2": "GPIO1"}, (160.02, 193.04, 0), (76.0, 46.0, 90), note="1%"),
    Part("R8", "Device:R", "20k", R0805, {"1": "GPIO1", "2": "GND"}, (172.72, 200.66, 0), (76.0, 40.0, 90), note="1%"),
    Part("C11", "Device:C", "100n", C0805, {"1": "GPIO1", "2": "GND"}, (187.96, 200.66, 0), (76.0, 34.0, 90)),

    # ------------------------------------------------------------ mic, button
    Part("J4", "Connector_Generic:Conn_01x06", "INMP441", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
         {"1": "+3V3", "2": "GND", "3": "GND", "4": "MIC_WS", "5": "MIC_SCK", "6": "GPIO6"},
         (274.32, 134.62, 0), (41.5, 58.0, 0), note="1 VDD, 2 GND, 3 L/R (GND = left), 4 WS, 5 SCK, 6 SD"),
    Part("R9", "Device:R", "33R", R0805, {"1": "GPIO4", "2": "MIC_SCK"}, (236.22, 127.0, 90), (37.5, 47.8, 0),
         note="damps the clock edge on the mic cable"),
    Part("R10", "Device:R", "33R", R0805, {"1": "GPIO5", "2": "MIC_WS"}, (236.22, 139.7, 90), (37.5, 50.4, 0)),
    Part("C12", "Device:C", "100n", C0805, {"1": "+3V3", "2": "GND"}, (256.54, 114.3, 0), (38.0, 44.0, 0)),
    Part("J5", "Connector_Generic:Conn_01x02", "Button", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
         {"1": "BTN", "2": "GND"}, (274.32, 167.64, 0), (36.5, 60.0, 0), note="external push button, same as BOOT"),
    Part("R12", "Device:R", "330R", R0805, {"1": "GPIO0", "2": "BTN"}, (241.3, 167.64, 90), (33.0, 57.0, 90)),

    # ------------------------------------------------------- dev board, I/O
    Part("J6", "Connector_Generic:Conn_01x22", "DevKit J1", "Connector_PinSocket_2.54mm:PinSocket_1x22_P2.54mm_Vertical",
         _row(J1_PINS), (330.2, 88.9, 0), (ROW_J1_X, PIN1_Y, 0), note="ESP32-S3 left header (3V3 ... 5V GND); 8.5 mm tall socket"),
    Part("J7", "Connector_Generic:Conn_01x22", "DevKit J3", "Connector_PinSocket_2.54mm:PinSocket_1x22_P2.54mm_Vertical",
         _row(J3_PINS), (375.92, 88.9, 0), (ROW_J3_X, PIN1_Y, 0), note="ESP32-S3 right header (GND TX RX ...); 8.5 mm tall socket"),
    Part("J8", "Connector_Generic:Conn_01x05", "AUX", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
         {"1": "+3V3", "2": "GPIO7", "3": "GPIO15", "4": "GPIO16", "5": "GND"}, (330.2, 187.96, 0), (75.5, 22.0, 0),
         note="spare GPIO for add-ons"),
    Part("J9", "Connector_Generic:Conn_02x06_Odd_Even", "Wire mode", "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical",
         {"1": "5V_DEV", "2": "GND", "3": "+3V3", "4": "GND", "5": "GPIO4", "6": "GPIO5",
          "7": "GPIO6", "8": "GPIO12", "9": "GPIO13", "10": "GPIO1", "11": "GPIO48", "12": "GPIO0"},
         (370.84, 187.96, 0), (37.0, 20.5, 0),
         note="every dev-board signal; wire a board with a different pinout here instead of using J6/J7"),

    # ------------------------------------------------------------- mechanics
    *[Part(f"H{i + 1}", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
           {"1": "GND"}, (314.96 + 25.4 * i, 228.6, 0), (x, y, 0)) for i, (x, y) in enumerate(HOLES)],
]

# Power-flag symbols for ERC (schematic only).
PWR_FLAGS = [("VIN_RAW", (55.88, 63.5)), ("GND", (111.76, 66.04)), ("+3V3", (243.84, 111.76)),
             ("5V_DEV", (248.92, 40.64))]

# Track widths per net (mm); everything else uses SIGNAL_W.
SIGNAL_W = 0.3
NET_WIDTH = {
    "VIN_RAW": 1.0, "VIN_FUSED": 1.0, "VIN": 0.8, "+5V": 0.6, "5V_DEV": 0.6, "BUCK_SW": 0.6,
    "BRIDGE_OUT1": 0.5, "PIEZO_A": 0.6, "PIEZO_B": 0.5, "LED_VDD": 0.4, "+3V3": 0.4, "GND": 0.4,
}
