# CSI tech notes for ESP32-S3: ESPectre, esp-csi, breathing, localisation, crowded RF

Researched 2026-11-28. Target: ESP32-S3-DevKitC-1 (N16R8), Arduino-ESP32 core 4.0.0 (ESP-IDF 6.1.1).
Tags: **[VERIFIED]** means read in source code or headers. **[LOCAL]** means checked in the installed Arduino S3 libs at
`%LOCALAPPDATA%\Arduino15\packages\esp32\tools\esp32s3-libs\4.0.0\include\...`. **[UNVERIFIED]** means a claim I could not confirm. **[OPINION]** means engineering judgement, not a source.

---

## 0. TL;DR decisions

- **TX rate:** ESP-NOW's default 1 Mbps rate produces no OFDM training field, so it gives no useful CSI. Force a rate per peer with `esp_now_set_peer_rate_config()`, for example `WIFI_PHY_MODE_HT20` + `WIFI_PHY_RATE_MCS0_LGI`. `esp_wifi_config_espnow_rate()` does not exist in the IDF 6.1.1 headers **[LOCAL]**.
- **Channel width:** use HT20 with `WIFI_SECOND_CHAN_NONE`. A received HT20 packet on the S3 gives `len = 256` B (LLTF 128 B + HT-LTF 128 B). The HT-LTF has 56 valid subcarriers, ±1..±28.
- **AGC:** keep AGC on. Normalise per packet with std/mean across subcarriers (ESPectre) or with an L2 norm. The Espressif `esp_csi_gain_ctrl` library ships prebuilt `.a` files for IDF 4.4–6.0 only, with **no 6.1 build**.
- **Motion and empty detection:** ESPectre's recipe is CV turbulence on 12 fixed subcarriers, Hampel(7, 5 MAD), a 1 s window at 100 pps, lag-1 autocorrelation plus IQR/mean, and 4/3 hit hysteresis.
- **Breathing and still presence:** this works only on short, quiet links. ESPectre's own data shows weak separation (AUC ≈ 0.63). Treat it as the fragile part of the demo.
- **Channel 13 in Singapore:** `"SG"` is **not** in `esp_wifi_set_country_code()`'s supported list **[LOCAL]**. Use `esp_wifi_set_country()` with a manual `{cc "SG", schan 1, nchan 13}` struct.

---

## 1. ESPectre (francescopace/espectre), current release 3.2.2 (2026-11-25)

Sources:
- README: https://github.com/francescopace/espectre/blob/main/README.md
- Algorithms: https://github.com/francescopace/espectre/blob/main/docs/ALGORITHMS.md
- CSI acquisition: https://github.com/francescopace/espectre/blob/main/docs/CSI.md
- Changelog: https://github.com/francescopace/espectre/blob/main/docs/CHANGELOG.md
- Features: https://github.com/francescopace/espectre/blob/main/docs/FEATURES.md
- Performance: https://github.com/francescopace/espectre/blob/main/docs/performance/README.md

### 1.1 Pipeline today (v3.x) [VERIFIED, ALGORITHMS.md]

```text
CSI packet -> fixed 12-subcarrier amplitudes -> CV turbulence (std/mean)
           -> optional Hampel / low-pass -> 56-bin live complex profile
           -> detector features -> thresholded motion state
```

- **Turbulence (the "spatial turbulence" feature):** the coefficient of variation **across subcarriers within one packet**, `t_i = std(A_i)/mean(A_i)`. It is gain-invariant: `CV(kA) = CV(A)`.
- **Fixed subcarrier set**, centred convention with bin 32 = DC: `[4, 8, 13, 18, 23, 28, 36, 41, 46, 51, 56, 60]`, which is ±4, ±9, ±14, ±19, ±24, ±28.
  - The set is chosen from measured channel coherence. Motion perturbation stays coherent over about 10 subcarriers, so spreading the tones gives independent looks.
  - Native ESP order `0~31, -32~-1` must be rotated (fftshift) first.
- **NBVI is gone.** It is historical, from v1.5.0 (2025-12-03): `NBVI = 0.3 × (σ/μ²) + 0.7 × (σ/μ)`, claimed "F1 97.6%, recall 95.3%, precision 100%".
  - v3.0 removed `selected_subcarriers` and `segmentation_threshold`.
  - **Moving Variance Segmentation (MVS)** was added in v1.2.0 and renamed to `lightweight` in v3.0 [CHANGELOG].
- **Hampel filter**: enabled by default, `window=7`, `threshold=5.0` MAD. It runs on the scalar turbulence stream and replaces an outlier with the window median.
- **Low-pass filter**: a first-order Butterworth IIR. It is off by default, and its coefficients assume a nominal 100 Hz rate.
- **Timing** (driven by elapsed time, not by packet counts):

| Parameter | Value |
|---|---|
| Detector window | 1000 ms (100 slots at 100 pps) |
| Evaluation interval | 250 ms |
| `csi_target_pps` | 100 (one 10 ms slot) |
| Minimum valid occupancy | 70 % of slots |
| Autocorrelation lag | 10 ms (1 slot) |
| Hits to enter MOTION / leave it | `motion_on_hits=4` (about 0.75–1.0 s) / `motion_off_hits=3` (about 0.5–0.75 s) |

- **Temporal admission:**
  - At most one packet is admitted per 10 ms slot: the packet closest to the slot centre.
  - Duplicate and out-of-order timestamps are rejected.
  - A gap as long as one window clears history.
  - On congested channels, use `csi_sample_spacing: distinct`, which handles back-to-back pairs.
  - From ADR `2026-08-15-use-fixed-temporal-csi-admission.md`: "idle-vs-motion AUC stays near full at 70% and collapses around 50%".
- **Lightweight detector:**
  - Features: `turb_autocorr`, the lag-1 autocorrelation of the turbulence series over the window, and `turb_iqr_over_mean_aggr = (Q75−Q25)/|mean|`. The second uses turbulence computed on 5-bin neighbourhood means (W=5) around each selected tone.
  - It applies a fixed logistic fusion: `logit = b + w_ac·z(ac) + w_iqr·z(iqr)`, then `p > threshold`.
- **High-Accuracy detector:**
  - An 8-feature MLP: 8→24→12→1, 529 parameters, threshold 0.5, no calibration.
  - Features: `turb_iqr_over_mean_aggr`, `turb_autocorr`, `turb_zcr`, `l1_delta_lag_ratio` (lag 100 ms), and four `chan_shape_*` features over the 56 live bins.
- **Calibration (Lightweight only):**
  - Start: 10 s of quiet, ready evaluations (about 40), extended in 5 s steps up to 30 s if a burst is found.
  - Formula: `adapted_logit = logit(base) + 0.5·(startup_q95 − train_idle_q95)`.
  - Bounds: the result is clamped to `[0.095, 0.987]`, and a threshold above 0.89 triggers a "noisy-link" warning.
  - Settled-level recovery: every 20 evaluations, it keeps the maximum over 12 blocks with a 2.7-logit margin. This means about 60 s of quiet dwell, and it can only **lower** the threshold.
- **AGC:** ADR `2026-07-04-keep-agc-active...` says "No hardware gain lock in production. AGC stays on for every chip."
  - Gain lock in v2.2 to 2.x caused "instability, and Wi-Fi RX/TX problems that could add packet loss".
  - https://github.com/francescopace/espectre/blob/main/docs/adr/2026-07-04-keep-agc-active-and-standardize-cv-normalization.md

### 1.2 Traffic and packet facts relevant to us [VERIFIED, CSI.md]

- Quote: "ESP-NOW's default 1 Mbps rate does not supply the required OFDM training field." Configure either source at **HT20 MCS0**.
- Supported external sources are **unicast** ESP-NOW and direct Null Data. Quote: "Broadcast traffic does not give reliable HT20 CSI; use unicast or multicast."
  - In context, this sentence refers to host or AP-relayed broadcast. Espressif's own `csi_send` uses broadcast ESP-NOW with a per-peer rate config (see §2), so a rate-forced ESP-NOW broadcast probably works. Verify on the bench: check `rx_ctrl.sig_mode==1` and `len==256`.
- Validated pairs: "C3 transmitter to S3 receiver | Direct Null Data and unicast ESP-NOW | Valid CSI with HT20 and LLTF profiles" (ADR `2026-08-23-standardize-managed-csi-traffic-sources.md`).
- Direct-link geometry note: "Reflected paths can make movement outside it visible, and movement inside it can still be missed."
- Airtime model: ESP-NOW at 100 pps uses about 1.5–1.6 % of the channel per device; ping uses about 4.2 %.
- Crowded-air measurement: "for packets delayed over 2 ms, measured occupied airtime explained a median 90.7% of the wait, mostly 1 Mbps beacons from six nearby BSSIDs" (same ADR).

### 1.3 Reported limits [VERIFIED, README + perf report]

- "One board covers one area, so plan on one board per room."
- It "does not identify people, count them, prove that a room is empty".
- Holdout replay with the 4/3 hit filter:
  - Filtered recall is about 98 % for both detectors.
  - Lightweight's idle false-alarm rate ranges from 3 to 149 alarms/h. High Accuracy reported 0 alarms/h on these sets.
  - On an S3 empty-room recording, Lightweight produced 18 alarms/h (1.02 % FP).
- On the ESP32-S3 benchmark, the Native Lightweight build ran at about 93.5 pps, 93.5 % occupancy and 6.6 % CPU (`docs/performance/ESP32-S3.md`).
- **Static presence and breathing:** the "Narrowband micro-motion energy" feature is **Deferred**:
  - Method: normalise each packet's 56-bin amplitude by its L2 norm, average into 10 Hz bins, use 60 s windows every 10 s, and detrend.
  - Breathing band: 0.13–0.6 Hz. Analysis band: 0.05–5 Hz. The top three PCA components are used.
  - Pooled window AUC was **0.63**. S3 reached 0.79, and C6 / ESP32 were below 0.5.
  - Only 8 of 50 presence files exceeded the empty q95. "Phase stayed at noise level."
  - Decision: "Not decidable from current data." https://github.com/francescopace/espectre/blob/main/docs/FEATURES.md

---

## 2. Espressif esp-csi (`csi_send`, `csi_recv`, esp-radar)

Sources:
- https://github.com/espressif/esp-csi/blob/master/examples/get-started/csi_send/main/app_main.c
- https://github.com/espressif/esp-csi/blob/master/examples/get-started/csi_recv/main/app_main.c
- `sdkconfig.defaults` in the same folders
- IDF CSI guide: https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/wifi-driver/wifi-vendor-features.html#wi-fi-channel-state-information

### 2.1 Wi-Fi setup in the official examples [VERIFIED]

- Channel `CONFIG_LESS_INTERFERENCE_CHANNEL 11`. Bandwidth `WIFI_BW_HT40` with `WIFI_SECOND_CHAN_BELOW`.
- `WIFI_PS_NONE`. Mode `WIFI_MODE_STA`, no AP connection. Sender MAC is fixed with `esp_wifi_set_mac(WIFI_IF_STA, {0x1a,0,0,0,0,0})`. Rate is `CONFIG_SEND_FREQUENCY 100` Hz, paced with `usleep`.
- The rate is forced with **`esp_now_set_peer_rate_config()`**:

```c
esp_now_peer_info_t peer = { .channel = 11, .ifidx = WIFI_IF_STA, .encrypt = false,
                             .peer_addr = {0xff,0xff,0xff,0xff,0xff,0xff} };   // broadcast
esp_now_init(); esp_now_set_pmk((uint8_t*)"pmk1234567890123"); esp_now_add_peer(&peer);
esp_now_rate_config_t rate_config = { .phymode = WIFI_PHY_MODE_HT40,      // we'd use WIFI_PHY_MODE_HT20
                                      .rate = WIFI_PHY_RATE_MCS0_LGI, .ersu = false, .dcm = false };
esp_now_set_peer_rate_config(peer.peer_addr, &rate_config);
esp_now_send(peer.peer_addr, (uint8_t*)&count, sizeof(count));   // 4-byte counter payload
```

- Constants in IDF 6.1.1 **[LOCAL]**:
  - `esp_now_rate_config_t` is a typedef of `wifi_tx_rate_config_t {phymode, rate, ersu, dcm}`.
  - `WIFI_PHY_RATE_MCS0_LGI = 0x10` (6.5 Mbps on HT20). `WIFI_PHY_RATE_6M = 0x0B` (legacy OFDM, which gives LLTF only). `WIFI_PHY_RATE_1M_L = 0x00` is the DSSS default and gives no CSI.
  - `WIFI_PHY_MODE_HT20` and `WIFI_PHY_MODE_11G` exist.
- **IDF v5 to v6 changes:**
  - `esp_wifi_config_espnow_rate()` is **absent** from the 6.1.1 headers; grep found 0 hits **[LOCAL]**. Use `esp_now_set_peer_rate_config()`. The IDF version where it was removed is **[UNVERIFIED]**.
  - esp-csi adds `#if ESP_IDF_VERSION >= 6.0: #define ESP_IF_WIFI_STA ESP_MAC_WIFI_STA`, so the old `ESP_IF_WIFI_STA` alias is gone. Use `WIFI_IF_STA` **[VERIFIED]**.
  - Station traffic alternatives: `esp_wifi_config_80211_tx_rate(ifx, rate)` (S3, C3, ESP32) and `esp_wifi_config_80211_tx(ifx, &wifi_tx_rate_config_t)` (C5). Both are present **[LOCAL]**.
- `sdkconfig.defaults`:

  | Board | Settings |
  |---|---|
  | TX | `CONFIG_ESP_WIFI_CSI_ENABLED=y`, `CONFIG_ESP_WIFI_AMPDU_TX_ENABLED=n`, `CONFIG_ESP_WIFI_DYNAMIC_TX_BUFFER_NUM=128`, `CONFIG_FREERTOS_HZ=1000` |
  | RX | `CONFIG_ESP_WIFI_DYNAMIC_RX_BUFFER_NUM=128`, `CONFIG_ESP_CONSOLE_UART_BAUDRATE=921600` |

  The Arduino 4.0.0 prebuilt sdkconfig has `CONFIG_ESP_WIFI_AMPDU_TX_ENABLED=1` and `DYNAMIC_RX_BUFFER_NUM 32` **[LOCAL]**, and you can't change it without a custom lib build. A-MPDU doesn't apply to ESP-NOW **[OPINION]**.
  - FreeRTOS tick: esp-csi sets 1000 Hz. In Arduino, `usleep`/`delay` granularity is 1 ms at the default tick **[UNVERIFIED for 4.0.0]**. Use `esp_timer` for the 10 ms TX period.

### 2.2 Receiver config for ESP32-S3 [VERIFIED csi_recv + LOCAL header]

```c
esp_wifi_set_promiscuous(true);                // csi_recv enables sniffer mode
wifi_csi_config_t csi_config = {               // ESP32 / S2 / S3 / C3 struct layout
    .lltf_en = true, .htltf_en = true, .stbc_htltf2_en = true,
    .ltf_merge_en = true, .channel_filter_en = true,
    .manu_scale = false, .shift = false,       // header also has: bool dump_ack_en
};
esp_wifi_set_csi_config(&csi_config);
esp_wifi_set_csi_rx_cb(wifi_csi_rx_cb, NULL);
esp_wifi_set_csi(true);
// In the callback: filter on info->mac == sender MAC. The payload sequence number is read at info->payload + 15.
```

- From the IDF 6.1.1 header comments **[LOCAL]**:
  - `ltf_merge_en`: "generate htltf data by averaging lltf and ht_ltf data when receiving HT packet".
  - `channel_filter_en`: "smooth adjacent sub-carrier. Disable it to keep independence of adjacent sub-carrier."
  - **[OPINION]** For sensing, consider `channel_filter_en=false` and `ltf_merge_en=false` so you read the raw HT-LTF.
- `wifi_csi_info_t` (6.1.1) has these fields: `rx_ctrl, mac[6], dmac[6], first_word_invalid, buf (int8_t*), len, hdr, payload, payload_len, rx_seq`.
- On the S3, `rx_ctrl.noise_floor` is **reserved** (marked as `unsigned : 8`). It is only valid on the classic ESP32 **[LOCAL]**.
- The callback "runs from Wi-Fi task… do not do lengthy operations… post necessary data to a queue" (IDF guide).

### 2.3 Buffer layout on ESP32-S3 (IDF guide table) [VERIFIED]

- Each subcarrier is 2 bytes, **imaginary first, then real**, as int8. The LTF order is LLTF, HT-LTF, STBC-HT-LTF.

| Secondary channel | Packet | Contents | `len` |
|---|---|---|---|
| none | non-HT 20 MHz | LLTF `0~31,-32~-1` | **128** |
| none | HT 20 MHz, non-STBC | LLTF + HT-LTF, each `0~31,-32~-1` | **256** |
| none | HT 20 MHz, STBC | LLTF + HT-LTF + STBC-HT-LTF | **384** |
| below | HT 40 MHz, non-STBC | LLTF `0~63` + HT-LTF `0~63,-64~-1` | 384 |
| below | HT 40 MHz, STBC | adds STBC | 612 |

- Valid byte ranges for HT20 non-STBC, from esp-radar's `csi_sub_carrier_table.c` [VERIFIED]:
  - LLTF: `{76,128},{2,54}`, which is subcarriers −26..−1 and +1..+26 (52 valid).
  - HT-LTF: `{200,256},{130,186}`, which is −28..−1 and +1..+28 (56 valid).
  - DC (index 0) and the guard bins are null.
  - Source: esp-radar 0.3.4 component zip, https://components.espressif.com/components/espressif/esp-radar
- `first_word_invalid`: "first four bytes of CSI data is invalid due to a hardware limitation in ESP32-S3". In the native order this is subcarriers 0 and +1 of the LLTF; ESPectre fills +1 from +2.
- Pilot tones for HT20 are ±7 and ±21 (IDF guide table).

### 2.4 AGC and FFT gain on ESP32-S3 [VERIFIED]

- `csi_recv` (S3, C3, C5, C6, C61 define `CONFIG_GAIN_CONTROL 1`) uses the `espressif/esp_csi_gain_ctrl` component:

```c
esp_csi_gain_ctrl_get_rx_gain(rx_ctrl, &agc_gain, &fft_gain);
if (s_count < 100)       esp_csi_gain_ctrl_record_rx_gain(agc_gain, fft_gain);   // baseline = median
else if (s_count == 100) esp_csi_gain_ctrl_get_rx_gain_baseline(&agc_base, &fft_base);
esp_csi_gain_ctrl_get_gain_compensation(&compensate_gain, agc_gain, fft_gain);
out_value = (int16_t)(compensate_gain * info->buf[i]);
// optional: esp_csi_gain_ctrl_set_rx_force_gain(agc_base, fft_base)  ("may cause packet loss")
```

- **Compensation formula: [UNVERIFIED].** The component is closed source.
  - v0.1.5 ships only `libesp_csi_gain_ctrl.a` for IDF `4.4, 5.0–5.5, 6.0`, and the CMake path is `${IDF_VERSION_MAJOR}.${IDF_VERSION_MINOR}/${target}`.
  - So there is **no library for 6.1 (our Arduino core)**. Assume it does not link.
  - Source: https://components.espressif.com/components/espressif/esp_csi_gain_ctrl (zip inspected).
- **Reading the gain yourself.** ESPectre 2.5.0 `gain_controller.h` overlays a hidden-field struct on the start of `wifi_csi_info_t` / `rx_ctrl`:

```c
typedef struct {
    unsigned : 32; unsigned : 32; unsigned : 32; unsigned : 32; unsigned : 32;
    unsigned : 16; signed fft_gain : 8; unsigned agc_gain : 8;  // S3/C3/C5/C6
    unsigned : 32; unsigned : 32; unsigned : 32; unsigned : 32; unsigned : 32; unsigned : 32;
} wifi_pkt_rx_ctrl_phy_t;
const wifi_pkt_rx_ctrl_phy_t *phy = (const wifi_pkt_rx_ctrl_phy_t *)info;   // info = wifi_csi_info_t*
// Gain lock (undocumented PHY blob symbols):
extern "C" void phy_fft_scale_force(bool force_en, int8_t force_value);
extern "C" void phy_force_rx_gain(int force_en, int force_value);
```

- Source: https://github.com/francescopace/espectre/blob/2.5.0/components/espectre/gain_controller.h
- ESPectre's notes on gain lock:
  - Calibrate on the median of 300 packets.
  - "AGC < 30: freezes after gain lock" (`MIN_SAFE_AGC = 30`).
  - Gain lock was later removed from production.
- Both PHY symbol strings are present in the Arduino 4.0.0 `lib/libphy.a` **[LOCAL]**. Linking them is still **[UNVERIFIED]**.
- **Recommendation [OPINION, backed by ESPectre's ADR]:** don't lock or compensate. Use per-packet ratio features:
  - CV = std/mean, or
  - amplitude / ‖amplitude‖₂.
- Log `agc_gain` and reset baselines when it jumps.

### 2.5 esp-radar algorithm (presence = "wander", motion = "jitter") [VERIFIED headers, core math closed]

- `wifi_radar_info_t` exposes `waveform_wander` (presence) and `waveform_jitter` (motion), both in [0,1] where "smaller = more stable".
- Calibration (`esp_radar_train_start/stop`) returns:
  - `wander_threshold` = the mean background wander, and
  - `jitter_threshold` = the calibrated reference.
- Constants: `CSI_WANDER_NUM 10`, `RADAR_BUFF_NUM 3`, `RADAR_OUTLIERS_THRESHOLD 0.005f`, `RADAR_MOTION_DEC_WINDOW_DEFAULT 4`. Presence and motion each use a "filter outliers" N-of-M rule (`predict_outliers_number` default 2).
- The core compute (`esp_radar_motion_dec_*`) lives in a separate prebuilt component (`esp_radar_motion_dec`), and esp-radar needs `idf >= 5.4`. It is **not practical under Arduino 6.1** **[OPINION]**.
- Source: esp-radar 0.3.4 zip (`include/esp_radar.h`, `src/esp_radar.c`). The console_test README says to "Test in an unmanned environment", and that an "external IPEX antenna is better than PCB antenna, PCB antenna has directivity" (esp-csi README).

---

## 3. Breathing and respiration rate with ESP32 CSI

- **COMP3516 (HKU, Apr 2025), ESP32, fully on-board** [VERIFIED, report PDF]:
  - Report: https://yuyueminaustin.github.io/interesting/COMP3516_Group_Project_Report.pdf
  - Code: https://github.com/YuyueminAustin/COMP3516-WiFi (access by request) and https://github.com/HeEntong/COMP3516-Group-Project-Local-Test-Code
  - Signal: amplitude-squared power `G(t,f)=|H(t,f)|²` on 57 subcarriers from a 114-B buffer; phase discarded.
  - Rate: 100 Hz input, **downsampled to 25 Hz** (keep 1 in 4), with a FIFO of 200 frames (8 s).
  - Motion: WiDetect-style statistic `φ(f) = ACF_G(lag = 1/Fs, f)`, averaged over subcarriers, giving MOTION if `ψ̂ > η` with **η = 0.4**, window 200, step 25. Benchmark accuracy was 98 % static and 99 % motion.
  - Breathing: maximum-ratio combination of per-subcarrier ACFs weighted by `φ(f)`, keeping the **top M = 10 subcarriers**, then a width-4 smoothing filter.
  - Rate: take the **first ACF peak** with lag in `[⌊60·Fs/30⌋, ⌈60·Fs/8⌉]` (8–30 BPM), then `BPM = 60·Fs/τ_peak`.
  - Result: **MAE ≈ 2 BPM**. Geometry was a desk-scale setup (both boards on a desk beside the seated subject, per their Fig. 2).
  - The authors say breathing is "hindered by poor data quality, sometimes resulting in undetected peaks."
- **ESPectre breathing probe** (§1.3, negative result): 0.13–0.6 Hz band, 60 s windows at 10 Hz, L2-normalised amplitude, top-3 PCA.
  - Weak and session-dependent: pooled AUC 0.63.
  - "Phase stayed at noise level, except a few tones on the strongest files."
- **SA-WiSense (arXiv 2507.17623), "commodity ESP32 microcontrollers"** [VERIFIED abstract only]:
  - Single-antenna phase is corrupted by random offsets, and these offsets cause blind spots.
  - Fix: a **cross-subcarrier CSI ratio (CSCR)** `H(f1)/H(f2)` cancels the common offsets, and a genetic algorithm picks the subcarrier pairs that maximise sensing SNR.
  - Reports a "91.2% detection rate at up to 8.0 m". Window, filters and BPM error are **[UNVERIFIED]**.
  - https://arxiv.org/abs/2507.17623
- **RuView (ex wifi-densepose, ruvnet)**:
  - Claims "vitals from CSI amplitude and phase variance… via FFT", a 6–30 BPM breathing range, and that breathing "stabilises after ~60 s".
  - No accuracy figures. Throughput and test counts are self-reported, and the server falls back to **simulated** CSI when it has no frames.
  - **[UNVERIFIED]**. Sources: https://github.com/ruvnet/RuView/issues/34 and https://www.cnx-software.com/2026/03/26/ruview-project-leverages-esp32-nodes-for-presence-detection-pose-estimation-and-breathing-heart-rate-monitoring/
- Not read in full: JCDE 2022 ESP32 breathing paper (DC removal, band-pass, spectral peak; cutoffs **[UNVERIFIED]**), https://academic.oup.com/jcde/article/9/3/992/6590610. MDPI Appl. Sci. 14(15):6458 returned 403.
- **Recommended pipeline for us [OPINION, assembled from the above]:**
  1. 100 pps TX, then downsample or average to 10–25 Hz.
  2. Per packet, take the 52–56 HT-LTF amplitudes and divide by the L2 norm (gain cancels).
  3. Hampel-clean, then detrend each subcarrier over 30–60 s.
  4. Band-pass 0.1–0.6 Hz.
  5. Pick the top-k subcarriers by band-power fraction, or the first PCA component.
  6. Estimate BPM by FFT peak or ACF first peak, limited to 8–30 BPM.
  7. Declare "still person" only if motion is IDLE and band fraction > threshold for ≥ 30 s.
  - Phase is useless on a single antenna unless you use a cross-subcarrier ratio.
- **Geometry [OPINION, consistent with COMP3516's desk setup and SA-WiSense's ≤ 8 m]:**
  - Seat the subject with the chest in or next to the first Fresnel zone of a 1–2 m link.
  - Use a chair between or beside the boards at chest height.
  - Expect failure if anyone else walks within a few metres. Breathing displacement (mm) is orders of magnitude smaller than walking motion.

---

## 4. Localisation with few nodes

- **"Less is More: The Dilution Effect in Multi-Link Wireless Sensing" (arXiv 2602.10823)**: 9 × ESP32-C3, 72 links, 12 days, home environment.
  - A **single well-placed link beat the full 72-link mesh** (AUC 0.541 vs 0.489).
  - Placement mattered 2.7 times more than the classifier.
  - Links whose Fresnel zones miss the activity "add noise that overwhelms informative links". The authors released data, firmware and code.
  - Note: the AUCs are near chance, so naturalistic motion detection is hard.
  - https://arxiv.org/abs/2602.10823
- **PRISM (github Jayinaksha/PRISM)**: a single ESP32 sniffer at about 100 Hz, 1 s windows, 135 features, RandomForest. https://github.com/Jayinaksha/PRISM
  - Room accuracy (Empty/A/B/C) was **73.3 %**; the corridor scored 81.4 % CV.
  - The repo says an earlier 96.3 % came from leaky overlapping-window CV and "failed in live use".
  - Errors fall mostly between neighbouring zones.
- **ESP32 RTI thesis (UCSC Sri Lanka)**: "effective localization… with as few as four ESP32" using CSI with ESP-NOW round-robin. Error metrics are **[UNVERIFIED]**; the PDF host refused the connection.
  - https://dl.ucsc.cmb.ac.lk/jspui/bitstream/123456789/4933/1/20002033%20-%20WDNC%20Weerasiri%20-%20Mr.%20WEERASIRI%20W.D.N.C..pdf
- Chaudhari et al. claim sub-metre grid device-free localisation with ESP32 links **[UNVERIFIED, search snippet only]**. An arXiv study using 3 anchors reached meter-level accuracy (2605.15593) **[UNVERIFIED]**.
- **Practical take [OPINION]:**
  - With 3–4 nodes, do **link-level zone voting**: one TX in the middle, receivers placed so that each link's LOS crosses one zone.
  - Zone = the receiver whose motion or shadowing score is highest relative to its own baseline.
  - Expect neighbouring-zone confusion. Don't promise more than "which of 3 zones", and only when one person is in the area.

---

## 5. Crowded RF and expo pitfalls

- **Country and channel 13:**
  - The default country is `"01"` (world safe mode): "`{.cc="01", .schan=1, .nchan=11, .policy=WIFI_COUNTRY_POLICY_AUTO}`" **[LOCAL esp_wifi.h]**.
  - The `esp_wifi_set_country_code()` supported list is "01, AT, AU, BE, BG, BR, CA, CH, CN, CY, CZ, DE, DK, EE, ES, FI, FR, GB, GR, HK, HR, HU, IE, IN, IS, IT, JP, KR, LI, LT, LU, LV, MT, MX, NL, NO, NZ, PL, PT, RO, SE, SI, SK, TW, US". **SG is not in it.**
  - Use the manual struct on **every** board (TX and RX), after `esp_wifi_init` / `WiFi.mode(WIFI_STA)`:

```c
wifi_country_t c = { .cc = "SG", .schan = 1, .nchan = 13, .max_tx_power = 20,
                     .policy = WIFI_COUNTRY_POLICY_MANUAL };   // MANUAL: don't let an AP's 802.11d IE override
esp_wifi_set_country(&c);                       // header: "discouraged… doesn't validate per-country rules"
esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW_HT20);
esp_wifi_set_channel(13, WIFI_SECOND_CHAN_NONE);
esp_wifi_set_ps(WIFI_PS_NONE);
```

  - `max_tx_power` units and field validation are **[UNVERIFIED]**. Check that `esp_wifi_get_channel()` returns 13.
  - The country config "is stored into flash" **[LOCAL]**.
  - Alternative: set a supported code that allows 13 (for example "CN" or "JP"). That is a regulatory label mismatch, so only do it if the manual struct fails **[OPINION]**.
  - If the boards connect to a phone hotspot or AP, they follow the AP's channel, and ESP-NOW peers must use the same channel.
- **Pick a quiet channel:** scan at the venue with `WiFi.scanNetworks()` and count BSSIDs and RSSI per channel. Ch 12 and 13 are often emptier because many US-locked devices don't use them **[OPINION]**.
  - Beacons at 1 Mbps from neighbouring BSSIDs dominate channel-access delay (ESPectre ADR above). Fewer BSSIDs means steadier CSI timing.
- **Keep the CSI rate stable:**
  - Pace TX with `esp_timer` at 10 ms.
  - Timestamp on RX with `rx_ctrl.timestamp` (µs).
  - Bin samples into fixed slots and track occupancy. Above 70 % is fine; at about 50 %, detection collapses (ESPectre).
  - Put a sequence counter in the ESP-NOW payload so you can measure loss.
  - Filter on the sender MAC: other ESP32s at the expo may also be broadcasting ESP-NOW.
  - Give each team TX a distinct custom MAC rather than the common `1a:00:00:00:00:00` from the esp-csi example. Many hackathon teams probably flash that example **[OPINION]**.
- **Motion outside the area of interest:**
  - Multipath makes motion outside the link visible (ESPectre CSI.md).
  - esp-csi says to test "in an unmanned environment".
  - At a crowded booth, expect walk-by false positives. Mitigations [OPINION]:
    - Use short links (0.5–2 m), with the subject between the boards.
    - Raise or lower the boards so the LOS passes at chest height of a seated person, away from the aisle.
    - Use the LOS-shadow feature: the drop in mean amplitude or RSSI when the body blocks the LOS is much stronger than scattered walk-by motion.
    - Use a metal reflector or foil behind the boards, facing away from the aisle, to reduce sensitivity to the aisle side. The PCB antenna is directional (esp-csi README).
    - Recalibrate the empty baseline on-site, and use hysteresis (ESPectre 4/3 hits).
- **ESP32-S3-specific:** `first_word_invalid`; `noise_floor` reserved; AGC jumps (§2.4). The CSI callback runs in the Wi-Fi task, so queue the data and don't print 256 values per packet at 115200 baud. Use about 921600 or binary output, or decimate.
- **Hype check, RuView (wifi-densepose):**
  - An S3 pipeline exists: edge tiers 0/1/2 and UDP frames to a server on port 5005 at about 20 Hz.
  - It was verified on the "ESP32-S3-DevKitC-1". It had an N16R8 PSRAM watchdog crash, fixed in v0.6.6.
  - Pose has "no pretrained 17-keypoint model". `n_persons` is "a slot-capacity heuristic". Strong RF interference causes false-positive presence. The server can show **simulated** data.
  - The Home Assistant forum thread "Has anyone actually gotten RuView… to work in real world?" got no positive reports.
  - Verdict: it's usable as a CSI streamer, but its pose and vitals claims are unverified. Don't depend on it.
  - Sources: https://github.com/ruvnet/RuView/issues/34 and https://community.home-assistant.io/t/has-anyone-actually-gotten-ruview-wifi-densepose-to-work-in-real-world/1002053

---

## 6. Things I could not verify

- The `esp_csi_gain_ctrl` compensation formula (closed binary), and whether any 6.1 build exists. As of v0.1.5 (2026-02-10), none does.
- Whether `phy_force_rx_gain` / `phy_fft_scale_force` link and behave under Arduino 4.0.0.
- The exact IDF version that removed `esp_wifi_config_espnow_rate`.
- Whether `esp_wifi_set_country()` with `cc="SG"` and `nchan=13` is accepted on 6.1.1. Test it and check the return value.
- Whether broadcast ESP-NOW with `esp_now_set_peer_rate_config(ff:ff:..)` yields HT20 CSI as reliably as unicast. Espressif's example says yes (with HT40); ESPectre only validated unicast.
- The JCDE and MDPI ESP32 breathing papers' filter cutoffs. The UCSC RTI thesis accuracy.
