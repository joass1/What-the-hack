// Ripple node: turns the ESP32-S3's own Wi-Fi radio into a presence sensor.
//
// Every board runs this same sketch. Each node broadcasts a tiny ESP-NOW
// packet many times a second and, for every packet it hears from another
// Ripple node, reads the Channel State Information (CSI): how each of the
// ~56 Wi-Fi sub-carriers was bent by the room on the way over. People
// (even still, breathing ones) change that pattern.
//
// Core: arduino-esp32 4.0.0 (ESP-IDF 6.1). Board: ESP32-S3-DevKitC-1 (UART port).
// Compile: arduino-cli compile --fqbn esp32:esp32:esp32s3 ripple/firmware/ripple_node
//
// Serial: 921600 baud, text lines.
//   C,<src>,<seq>,<ms>,<rssi>,<noise>,<len>,<base64 I/Q>   one CSI frame (raw mode)
//   {"ev":...}                                             events and 1 Hz stats
// Commands (newline terminated): help | id | ch <1-13> | rate <0-200> |
//   raw <0|1> | sniff <0|1> | save

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <Preferences.h>

static const char *FW_VERSION = "ripple-0.1";
static const uint8_t LED_PIN = 38;           // on-board RGB LED (v1.1 board)
static const uint32_t SERIAL_BAUD = 921600;
static const uint8_t MAX_PEERS = 6;
static const uint16_t CSI_MAX_LEN = 256;     // LLTF + HT-LTF, 20 MHz
static const uint8_t QUEUE_LEN = 24;
static const uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
static const char MAGIC[4] = {'R', 'P', 'L', '1'};

struct __attribute__((packed)) BeaconPacket {
  char magic[4];
  uint8_t node;       // last byte of the sender's MAC
  uint8_t state;      // sender's presence state (0 empty, 1 still, 2 moving)
  uint16_t seq;
  uint32_t uptimeMs;
};

struct CsiFrame {
  uint8_t mac[6];
  int8_t rssi;
  int8_t noise;
  uint8_t sigMode;
  uint16_t len;
  uint16_t seq;
  uint32_t ms;
  int8_t buf[CSI_MAX_LEN];
};

struct Peer {
  uint8_t mac[6];
  bool used;
  uint32_t frames;      // CSI frames since last stat line
  int32_t rssiSum;
  uint32_t lastSeenMs;
};

// ---- settings (saved with "save") ----
static uint8_t gChannel = 11;
static uint16_t gTxRateHz = 100;
static bool gRaw = true;
static bool gSniff = false;

// ---- state ----
static Preferences prefs;
static uint8_t gMac[6];
static Peer gPeers[MAX_PEERS];
static CsiFrame gQueue[QUEUE_LEN];
static volatile uint8_t gHead = 0;   // written by Wi-Fi task
static volatile uint8_t gTail = 0;   // written by loop()
static volatile uint32_t gDropped = 0;
static volatile uint32_t gCsiTotal = 0;
static volatile uint32_t gTxOk = 0;
static volatile uint32_t gTxFail = 0;
static uint16_t gTxSeq = 0;
static uint8_t gMyState = 0;
static char gCmd[64];
static uint8_t gCmdLen = 0;

// ---------- small helpers ----------
static bool macEqual(const uint8_t *a, const uint8_t *b) { return memcmp(a, b, 6) == 0; }

static int findPeer(const uint8_t *mac) {
  for (int i = 0; i < MAX_PEERS; i++) {
    if (gPeers[i].used && macEqual(gPeers[i].mac, mac)) return i;
  }
  return -1;
}

static int addPeer(const uint8_t *mac) {
  int idx = findPeer(mac);
  if (idx >= 0) return idx;
  for (int i = 0; i < MAX_PEERS; i++) {
    if (!gPeers[i].used) {
      memcpy(gPeers[i].mac, mac, 6);
      gPeers[i].frames = 0;
      gPeers[i].rssiSum = 0;
      gPeers[i].lastSeenMs = millis();
      gPeers[i].used = true;
      return i;
    }
  }
  return -1;
}

static size_t base64Encode(const uint8_t *in, size_t n, char *out) {
  static const char T[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  size_t o = 0;
  for (size_t i = 0; i < n; i += 3) {
    uint32_t v = (uint32_t)in[i] << 16;
    if (i + 1 < n) v |= (uint32_t)in[i + 1] << 8;
    if (i + 2 < n) v |= in[i + 2];
    out[o++] = T[(v >> 18) & 63];
    out[o++] = T[(v >> 12) & 63];
    out[o++] = (i + 1 < n) ? T[(v >> 6) & 63] : '=';
    out[o++] = (i + 2 < n) ? T[v & 63] : '=';
  }
  out[o] = 0;
  return o;
}

// ---------- Wi-Fi callbacks (run in the Wi-Fi task: keep them short) ----------
static void onCsi(void *ctx, wifi_csi_info_t *info) {
  if (!info || !info->buf || info->len == 0) return;
  gCsiTotal++;
  if (!gSniff && findPeer(info->mac) < 0) return;   // only frames from Ripple nodes
  uint8_t next = (gHead + 1) % QUEUE_LEN;
  if (next == gTail) { gDropped++; return; }
  CsiFrame &f = gQueue[gHead];
  memcpy(f.mac, info->mac, 6);
  f.rssi = info->rx_ctrl.rssi;
  f.noise = info->rx_ctrl.noise_floor;
  f.sigMode = info->rx_ctrl.sig_mode;
  f.len = info->len > CSI_MAX_LEN ? CSI_MAX_LEN : info->len;
  f.seq = info->rx_seq;
  f.ms = millis();
  memcpy(f.buf, info->buf, f.len);
  gHead = next;
}

static void onNowRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len < (int)sizeof(BeaconPacket)) return;
  if (memcmp(data, MAGIC, 4) != 0) return;
  addPeer(info->src_addr);
}

static void onNowSent(const esp_now_send_info_t *info, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) gTxOk++; else gTxFail++;
}

// ---------- beacon task ----------
static void beaconTask(void *arg) {
  TickType_t last = xTaskGetTickCount();
  for (;;) {
    uint16_t hz = gTxRateHz;
    if (hz == 0) { vTaskDelay(pdMS_TO_TICKS(100)); last = xTaskGetTickCount(); continue; }
    BeaconPacket p;
    memcpy(p.magic, MAGIC, 4);
    p.node = gMac[5];
    p.state = gMyState;
    p.seq = gTxSeq++;
    p.uptimeMs = millis();
    esp_now_send(BROADCAST, (const uint8_t *)&p, sizeof(p));
    vTaskDelayUntil(&last, pdMS_TO_TICKS(1000 / hz));
  }
}

// ---------- radio setup ----------
// CSI capture options, changeable live with "csi <lltf> <htltf> <merge> <filter> <manu> <shift>".
static uint8_t gCsiOpt[6] = {1, 1, 0, 0, 0, 0};

static esp_err_t applyCsiConfig() {
  wifi_csi_config_t csi = {};
  csi.lltf_en = gCsiOpt[0];
  csi.htltf_en = gCsiOpt[1];
  csi.stbc_htltf2_en = false;
  csi.ltf_merge_en = gCsiOpt[2];
  csi.channel_filter_en = gCsiOpt[3];
  csi.manu_scale = gCsiOpt[4];
  csi.shift = gCsiOpt[5];
  csi.dump_ack_en = false;
  return esp_wifi_set_csi_config(&csi);
}

static void applyChannel() {
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_channel(gChannel, WIFI_SECOND_CHAN_NONE);
}

static void setPromiscuousFilter() {
  wifi_promiscuous_filter_t filt = {};
  filt.filter_mask = gSniff ? (WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_DATA)
                            : WIFI_PROMIS_FILTER_MASK_MGMT;
  esp_wifi_set_promiscuous_filter(&filt);
}

static void radioBegin() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_get_mac(WIFI_IF_STA, gMac);

  wifi_country_t country = {};
  memcpy(country.cc, "SG", 2);
  country.schan = 1;
  country.nchan = 13;
  country.policy = WIFI_COUNTRY_POLICY_MANUAL;
  esp_wifi_set_country(&country);
  esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW20);

  setPromiscuousFilter();
  applyChannel();

  esp_err_t err = esp_now_init();
  Serial.printf("{\"ev\":\"now_init\",\"err\":%d}\n", (int)err);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST, 6);
  peer.channel = 0;
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  err = esp_now_add_peer(&peer);
  // CSI only exists for OFDM frames. ESP-NOW defaults to 1 Mbps (802.11b, no
  // OFDM), so force 802.11n HT20 MCS0.
  esp_now_rate_config_t rate = {};
  rate.phymode = WIFI_PHY_MODE_HT20;
  rate.rate = WIFI_PHY_RATE_MCS0_LGI;
  esp_err_t rerr = esp_now_set_peer_rate_config(BROADCAST, &rate);
  Serial.printf("{\"ev\":\"now_peer\",\"err\":%d,\"rate_err\":%d}\n", (int)err, (int)rerr);
  esp_now_register_recv_cb(onNowRecv);
  esp_now_register_send_cb(onNowSent);

  esp_err_t e1 = applyCsiConfig();
  esp_err_t e2 = esp_wifi_set_csi_rx_cb(onCsi, nullptr);
  esp_err_t e3 = esp_wifi_set_csi(true);
  Serial.printf("{\"ev\":\"csi_init\",\"cfg\":%d,\"cb\":%d,\"en\":%d}\n", (int)e1, (int)e2, (int)e3);
}

// ---------- serial output ----------
static void printFrame(const CsiFrame &f) {
  static char b64[(CSI_MAX_LEN / 3 + 1) * 4 + 4];
  base64Encode((const uint8_t *)f.buf, f.len, b64);
  Serial.printf("C,%02x%02x,%u,%lu,%d,%d,%u,%s\n", f.mac[4], f.mac[5], f.seq,
                (unsigned long)f.ms, f.rssi, f.noise, f.len, b64);
}

static void printStats() {
  static uint32_t lastCsi = 0, lastOk = 0, lastFail = 0;
  uint32_t csi = gCsiTotal, ok = gTxOk, fail = gTxFail;
  Serial.printf("{\"ev\":\"stat\",\"ms\":%lu,\"ch\":%u,\"csi_all\":%lu,\"tx_ok\":%lu,\"tx_fail\":%lu,\"drop\":%lu,\"peers\":[",
                (unsigned long)millis(), gChannel, (unsigned long)(csi - lastCsi),
                (unsigned long)(ok - lastOk), (unsigned long)(fail - lastFail),
                (unsigned long)gDropped);
  lastCsi = csi; lastOk = ok; lastFail = fail;
  bool first = true;
  for (int i = 0; i < MAX_PEERS; i++) {
    Peer &p = gPeers[i];
    if (!p.used) continue;
    int rssi = p.frames ? (int)(p.rssiSum / (int32_t)p.frames) : 0;
    Serial.printf("%s{\"id\":\"%02x%02x\",\"hz\":%lu,\"rssi\":%d}", first ? "" : ",",
                  p.mac[4], p.mac[5], (unsigned long)p.frames, rssi);
    first = false;
    p.frames = 0;
    p.rssiSum = 0;
  }
  Serial.println("]}");
}

// In sniff mode: which transmitters are on this channel, and do they give CSI?
static void sniffAccount(const CsiFrame &f) {
  int idx = addPeer(f.mac);
  if (idx < 0) return;
  gPeers[idx].frames++;
  gPeers[idx].rssiSum += f.rssi;
  gPeers[idx].lastSeenMs = f.ms;
}

// ---------- commands ----------
static void saveSettings() {
  prefs.begin("ripple", false);
  prefs.putUChar("ch", gChannel);
  prefs.putUShort("rate", gTxRateHz);
  prefs.putBool("raw", gRaw);
  prefs.end();
}

static void loadSettings() {
  prefs.begin("ripple", true);
  gChannel = prefs.getUChar("ch", gChannel);
  gTxRateHz = prefs.getUShort("rate", gTxRateHz);
  gRaw = prefs.getBool("raw", gRaw);
  prefs.end();
}

static void printId() {
  Serial.printf("{\"ev\":\"id\",\"fw\":\"%s\",\"mac\":\"%02x:%02x:%02x:%02x:%02x:%02x\",\"node\":\"%02x%02x\",\"ch\":%u,\"rate\":%u,\"raw\":%d,\"sniff\":%d}\n",
                FW_VERSION, gMac[0], gMac[1], gMac[2], gMac[3], gMac[4], gMac[5],
                gMac[4], gMac[5], gChannel, gTxRateHz, gRaw ? 1 : 0, gSniff ? 1 : 0);
}

static void handleCommand(char *line) {
  int v = 0;
  int o[6];
  if (sscanf(line, "csi %d %d %d %d %d %d", &o[0], &o[1], &o[2], &o[3], &o[4], &o[5]) == 6) {
    for (int i = 0; i < 6; i++) gCsiOpt[i] = (uint8_t)o[i];
    esp_wifi_set_csi(false);
    esp_err_t e = applyCsiConfig();
    esp_wifi_set_csi(true);
    Serial.printf("{\"ev\":\"ack\",\"cmd\":\"%s\",\"err\":%d}\n", line, (int)e);
    return;
  }
  if (strcmp(line, "id") == 0) { printId(); return; }
  if (strcmp(line, "save") == 0) { saveSettings(); Serial.println("{\"ev\":\"ack\",\"cmd\":\"save\"}"); return; }
  if (strcmp(line, "help") == 0) {
    Serial.println("# commands: id | ch <1-13> | rate <0-200> | raw <0|1> | sniff <0|1> | save");
    return;
  }
  if (sscanf(line, "ch %d", &v) == 1 && v >= 1 && v <= 13) {
    gChannel = (uint8_t)v;
    applyChannel();
  } else if (sscanf(line, "rate %d", &v) == 1 && v >= 0 && v <= 200) {
    gTxRateHz = (uint16_t)v;
  } else if (sscanf(line, "raw %d", &v) == 1) {
    gRaw = v != 0;
  } else if (sscanf(line, "sniff %d", &v) == 1) {
    gSniff = v != 0;
    if (gSniff) memset(gPeers, 0, sizeof(gPeers));
    setPromiscuousFilter();
  } else {
    Serial.printf("{\"ev\":\"err\",\"cmd\":\"%s\"}\n", line);
    return;
  }
  Serial.printf("{\"ev\":\"ack\",\"cmd\":\"%s\"}\n", line);
}

static void readSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      gCmd[gCmdLen] = 0;
      if (gCmdLen > 0) handleCommand(gCmd);
      gCmdLen = 0;
    } else if (gCmdLen < sizeof(gCmd) - 1) {
      gCmd[gCmdLen++] = c;
    }
  }
}

// ---------- Arduino entry points ----------
void setup() {
  Serial.setTxBufferSize(16384);
  Serial.begin(SERIAL_BAUD);
  delay(300);
  rgbLedWrite(LED_PIN, 0, 0, 20);
  loadSettings();
  Serial.printf("\n{\"ev\":\"boot\",\"fw\":\"%s\",\"reason\":%d}\n", FW_VERSION, (int)esp_reset_reason());
  radioBegin();
  printId();
  xTaskCreatePinnedToCore(beaconTask, "beacon", 4096, nullptr, 5, nullptr, 1);
  rgbLedWrite(LED_PIN, 0, 20, 0);
}

void loop() {
  readSerial();

  while (gTail != gHead) {
    const CsiFrame &f = gQueue[gTail];
    if (gSniff) {
      sniffAccount(f);
    } else {
      int idx = findPeer(f.mac);
      if (idx >= 0) {
        gPeers[idx].frames++;
        gPeers[idx].rssiSum += f.rssi;
        gPeers[idx].lastSeenMs = f.ms;
      }
    }
    if (gRaw && Serial.availableForWrite() > 600) printFrame(f);
    gTail = (gTail + 1) % QUEUE_LEN;
  }

  static uint32_t lastStat = 0;
  uint32_t now = millis();
  if (now - lastStat >= 1000) {
    lastStat = now;
    printStats();
  }
  delay(1);
}
