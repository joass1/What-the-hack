#include "radio.h"

#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

namespace radio {

namespace {

constexpr uint8_t QUEUE_LEN = 24;
constexpr uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
constexpr char MAGIC[4] = {'R', 'P', 'L', '2'};
constexpr uint8_t ROLE_COUNT = 3;

Settings gSettings;
uint8_t gMac[6];
Peer gPeers[MAX_PEERS];
CsiFrame gQueue[QUEUE_LEN];
volatile uint8_t gHead = 0;      // written by the Wi-Fi task
volatile uint8_t gTail = 0;      // written by loop()
volatile uint32_t gDropped = 0;
volatile uint32_t gCsiAll = 0;
volatile uint32_t gTxOk = 0;
volatile uint32_t gTxFail = 0;
uint16_t gSeq = 0;

portMUX_TYPE gMux = portMUX_INITIALIZER_UNLOCKED;
Packet gOutgoing = {};
Packet gHeard[ROLE_COUNT] = {};
uint32_t gHeardMs[ROLE_COUNT] = {};
bool gHeardAny[ROLE_COUNT] = {};

bool isAmbientMatch(const uint8_t *m) {
  return gSettings.ambient && m[4] == gSettings.ambientMac4 &&
         (m[5] & 0xF0) == (gSettings.ambientMac5 & 0xF0);
}

int addPeer(const uint8_t *m, uint8_t role) {
  int idx = findPeer(m);
  if (idx >= 0) {
    gPeers[idx].role = role;
    return idx;
  }
  for (int i = 0; i < MAX_PEERS; i++) {
    if (gPeers[i].used) continue;
    memcpy(gPeers[i].mac, m, 6);
    gPeers[i].role = role;
    gPeers[i].frames = 0;
    gPeers[i].rssiSum = 0;
    gPeers[i].hz = 0;
    gPeers[i].rssi = 0;
    gPeers[i].lastSeenMs = millis();
    gPeers[i].used = true;
    return i;
  }
  return -1;
}

// Runs in the Wi-Fi task: keep it short.
void onCsi(void *ctx, wifi_csi_info_t *info) {
  if (!info || !info->buf || info->len == 0) return;
  gCsiAll++;
  const bool fromPeer = findPeer(info->mac) >= 0;
  const bool ambient = !fromPeer && isAmbientMatch(info->mac);
  if (!fromPeer && !ambient && !gSettings.sniff) return;
  const uint8_t next = (gHead + 1) % QUEUE_LEN;
  if (next == gTail) { gDropped++; return; }
  CsiFrame &f = gQueue[gHead];
  memcpy(f.mac, info->mac, 6);
  f.rssi = info->rx_ctrl.rssi;
  f.ambient = !fromPeer;
  f.len = info->len > CSI_MAX_LEN ? CSI_MAX_LEN : info->len;
  f.seq = info->rx_seq;
  f.ms = millis();
  memcpy(f.buf, info->buf, f.len);
  gHead = next;
}

void onNowRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len < (int)sizeof(Packet) || memcmp(data, MAGIC, 4) != 0) return;
  Packet p;
  memcpy(&p, data, sizeof(p));
  if (p.group != gSettings.group || p.role >= ROLE_COUNT) return;
  addPeer(info->src_addr, p.role);
  portENTER_CRITICAL(&gMux);
  gHeard[p.role] = p;
  gHeardMs[p.role] = millis();
  gHeardAny[p.role] = true;
  portEXIT_CRITICAL(&gMux);
}

void onNowSent(const esp_now_send_info_t *info, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) gTxOk++; else gTxFail++;
}

void beaconTask(void *arg) {
  TickType_t last = xTaskGetTickCount();
  for (;;) {
    const uint16_t hz = gSettings.txRateHz;
    if (hz == 0) {
      vTaskDelay(pdMS_TO_TICKS(100));
      last = xTaskGetTickCount();
      continue;
    }
    Packet p;
    portENTER_CRITICAL(&gMux);
    p = gOutgoing;
    portEXIT_CRITICAL(&gMux);
    memcpy(p.magic, MAGIC, 4);
    p.node[0] = gMac[4];
    p.node[1] = gMac[5];
    p.role = gSettings.role;
    p.group = gSettings.group;
    p.seq = gSeq++;
    esp_now_send(BROADCAST, (const uint8_t *)&p, sizeof(p));
    vTaskDelayUntil(&last, pdMS_TO_TICKS(1000 / hz));
  }
}

void applyPromiscuousFilter() {
  wifi_promiscuous_filter_t filt = {};
  filt.filter_mask = gSettings.sniff
      ? (WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_DATA)
      : WIFI_PROMIS_FILTER_MASK_MGMT;     // ESP-NOW and access-point beacons are management frames
  esp_wifi_set_promiscuous_filter(&filt);
}

esp_err_t applyCsiConfig() {
  wifi_csi_config_t csi = {};
  csi.lltf_en = true;
  csi.htltf_en = true;
  csi.stbc_htltf2_en = false;
  csi.ltf_merge_en = false;
  csi.channel_filter_en = false;
  csi.manu_scale = true;        // automatic scaling leaves only ~3 bits of amplitude
  csi.shift = gSettings.csiShift;
  csi.dump_ack_en = false;
  return esp_wifi_set_csi_config(&csi);
}

bool beginEspNow() {
  if (esp_now_init() != ESP_OK) return false;
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST, 6);
  peer.channel = 0;
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  if (esp_now_add_peer(&peer) != ESP_OK) return false;
  // CSI only exists for OFDM frames. ESP-NOW defaults to 1 Mbps (802.11b, no
  // OFDM), so force 802.11n HT20 MCS0.
  esp_now_rate_config_t rate = {};
  rate.phymode = WIFI_PHY_MODE_HT20;
  rate.rate = WIFI_PHY_RATE_MCS0_LGI;
  if (esp_now_set_peer_rate_config(BROADCAST, &rate) != ESP_OK) return false;
  esp_now_register_recv_cb(onNowRecv);
  esp_now_register_send_cb(onNowSent);
  return true;
}

}  // namespace

bool begin(const Settings &settings) {
  gSettings = settings;
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_get_mac(WIFI_IF_STA, gMac);

  wifi_country_t country = {};          // Singapore: channels 1 to 13
  memcpy(country.cc, "SG", 2);
  country.schan = 1;
  country.nchan = 13;
  country.policy = WIFI_COUNTRY_POLICY_MANUAL;
  esp_wifi_set_country(&country);
  esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW20);

  applyPromiscuousFilter();
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_channel(gSettings.channel, WIFI_SECOND_CHAN_NONE);

  if (!beginEspNow()) return false;
  if (applyCsiConfig() != ESP_OK) return false;
  if (esp_wifi_set_csi_rx_cb(onCsi, nullptr) != ESP_OK) return false;
  if (esp_wifi_set_csi(true) != ESP_OK) return false;
  xTaskCreatePinnedToCore(beaconTask, "beacon", 4096, nullptr, 5, nullptr, 1);
  return true;
}

void setChannel(uint8_t channel) {
  gSettings.channel = channel;
  esp_wifi_set_channel(channel, WIFI_SECOND_CHAN_NONE);
}

void setTxRate(uint16_t hz) { gSettings.txRateHz = hz; }

void setSniff(bool on) {
  gSettings.sniff = on;
  applyPromiscuousFilter();
}

void setAmbient(bool on, uint8_t mac4, uint8_t mac5) {
  gSettings.ambient = on;
  gSettings.ambientMac4 = mac4;
  gSettings.ambientMac5 = mac5;
}

void setCsiShift(uint8_t shift) {
  gSettings.csiShift = constrain(shift, CSI_SHIFT_MIN, CSI_SHIFT_MAX);
  esp_wifi_set_csi(false);
  applyCsiConfig();
  esp_wifi_set_csi(true);
}

void setRole(Role role, uint8_t group) {
  gSettings.role = role;
  gSettings.group = group;
}

const uint8_t *mac() { return gMac; }
Peer *peers() { return gPeers; }

int findPeer(const uint8_t *macAddress) {
  for (int i = 0; i < MAX_PEERS; i++) {
    if (gPeers[i].used && memcmp(gPeers[i].mac, macAddress, 6) == 0) return i;
  }
  return -1;
}

void clearPeers() { memset(gPeers, 0, sizeof(gPeers)); }

Counters counters() { return {gCsiAll, gTxOk, gTxFail, gDropped}; }

bool popFrame(CsiFrame &out) {
  if (gTail == gHead) return false;
  out = gQueue[gTail];
  gTail = (gTail + 1) % QUEUE_LEN;
  return true;
}

void setOutgoing(const Packet &packet) {
  portENTER_CRITICAL(&gMux);
  gOutgoing = packet;
  portEXIT_CRITICAL(&gMux);
}

bool latestFrom(Role role, Packet &out, uint32_t &ageMs) {
  bool any;
  uint32_t at;
  portENTER_CRITICAL(&gMux);
  any = gHeardAny[role];
  out = gHeard[role];
  at = gHeardMs[role];
  portEXIT_CRITICAL(&gMux);
  ageMs = millis() - at;
  return any;
}

}  // namespace radio
