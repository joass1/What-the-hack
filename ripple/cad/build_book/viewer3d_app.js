(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const viewport = $("viewport");
  const canvas = $("c");
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!window.THREE || !THREE.OrbitControls) {
    viewport.insertAdjacentHTML("beforeend", '<div class="nogl">The 3D library did not load. Check the connection and reload.</div>');
    return;
  }
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  } catch (e) {
    viewport.insertAdjacentHTML("beforeend", '<div class="nogl">This browser cannot show 3D (WebGL is off). The flat drawings are in the build book.</div>');
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 2, 30000);
  const controls = new THREE.OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.maxPolarAngle = Math.PI * 0.95;

  scene.add(new THREE.HemisphereLight(0xffffff, 0x556066, 0.85));
  const sun = new THREE.DirectionalLight(0xffffff, 0.75);
  sun.position.set(700, 1400, 1000);
  scene.add(sun);
  const fill = new THREE.DirectionalLight(0xffffff, 0.3);
  fill.position.set(-900, 500, -700);
  scene.add(fill);

  // ------------------------------------------------------------------ materials
  const M = {
    ply: new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0 }),
    plyEdge: new THREE.LineBasicMaterial(),
    burn: new THREE.LineBasicMaterial(),
    acrylic: new THREE.MeshPhysicalMaterial({ transparent: true, opacity: 0.3, roughness: 0.08, metalness: 0, side: THREE.DoubleSide, depthWrite: false }),
    acrEdge: new THREE.LineBasicMaterial(),
    frost: new THREE.LineBasicMaterial(),
    pcb: new THREE.MeshStandardMaterial({ roughness: 0.6 }),
    servo: new THREE.MeshStandardMaterial({ roughness: 0.55 }),
    dark: new THREE.MeshStandardMaterial({ roughness: 0.5 }),
    white: new THREE.MeshStandardMaterial({ roughness: 0.7 }),
    metal: new THREE.MeshStandardMaterial({ color: 0xb8c0c4, roughness: 0.35, metalness: 0.6 }),
    table: new THREE.MeshStandardMaterial({ roughness: 0.9 }),
    person: new THREE.MeshStandardMaterial({ transparent: true, opacity: 0.35, roughness: 0.9 }),
    radio: new THREE.LineDashedMaterial({ dashSize: 26, gapSize: 16, linewidth: 1 }),
    ir: new THREE.LineDashedMaterial({ dashSize: 14, gapSize: 10 }),
    wire: [0xd64541, 0x2f6fd6, 0x2b8a3e, 0xe0a030, 0x7a3fd1, 0x222222].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6 })),
  };
  const LAMP_COLORS = [0xff8a3d, 0xff8a3d, 0xff8a3d, 0xff8a3d, 0x3fd18a];
  const lampMats = LAMP_COLORS.map((c) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 0, roughness: 0.3, transparent: true, opacity: 0.9 }));
  const ledMat = new THREE.MeshStandardMaterial({ color: 0xfff2d0, emissive: 0xffb347, emissiveIntensity: 0, roughness: 0.3 });
  let grid = null;

  function applyTheme() {
    scene.background = new THREE.Color(css("--scene-bg"));
    M.ply.color.set(css("--wood"));
    M.plyEdge.color.set(css("--wood-edge"));
    M.burn.color.set(css("--burn"));
    M.acrylic.color.set(css("--acr"));
    M.acrEdge.color.set(css("--acr-edge"));
    M.pcb.color.set(css("--pcb"));
    M.servo.color.set(css("--servo"));
    M.dark.color.set(css("--dark"));
    M.white.color.set(css("--board-white"));
    M.table.color.set(css("--table"));
    M.person.color.set(css("--person"));
    M.radio.color.set(css("--radio"));
    M.ir.color.set(css("--ir"));
    if (grid) {
      grid.material.vertexColors = false;
      grid.material.color.set(css("--grid"));
      grid.material.needsUpdate = true;
    }
    updateState(state);
  }

  // ------------------------------------------------------------------ geometry helpers
  function shapeOf(part) {
    const s = new THREE.Shape(part.outer.map((p) => new THREE.Vector2(p[0], p[1])));
    part.holes.forEach((h) => s.holes.push(new THREE.Path(h.map((p) => new THREE.Vector2(p[0], p[1])))));
    return s;
  }

  // A cut part built in the XY plane, thickness along +Z; engraving on the front (+Z) face.
  function cutPart(name, t, acrylic) {
    const part = PARTS[name];
    const geo = new THREE.ExtrudeGeometry(shapeOf(part), { depth: t, bevelEnabled: false, curveSegments: 6 });
    const g = new THREE.Group();
    g.add(new THREE.Mesh(geo, acrylic ? M.acrylic : M.ply));
    g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, 25), acrylic ? M.acrEdge : M.plyEdge));
    part.engrave.forEach((pl) => {
      const pts = pl.map((p) => new THREE.Vector3(p[0], p[1], t + 0.25));
      g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), acrylic ? M.frost : M.burn));
    });
    return g;
  }

  // Put an XY-built object into a plane: "XY" faces +Z, "XZ" lies flat (shape y -> -Z, thickness up),
  // "ZY" stands sideways (shape x -> +Z, thickness -> -X).
  function inPlane(obj, plane) {
    const g = new THREE.Group();
    if (plane === "XZ") obj.rotation.x = -Math.PI / 2;
    if (plane === "ZY") obj.rotation.y = -Math.PI / 2;
    g.add(obj);
    return g;
  }

  function box(w, h, d, mat, x, y, z) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    return m;
  }

  function cyl(r, len, mat, x, y, z, axis) {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, 24), mat);
    if (axis === "z") m.rotation.x = Math.PI / 2;
    if (axis === "x") m.rotation.z = Math.PI / 2;
    m.position.set(x, y, z);
    return m;
  }

  function dashed(points, mat) {
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), mat);
    line.computeLineDistances();
    return line;
  }

  function anchor(parent, x, y, z) {
    const o = new THREE.Object3D();
    o.position.set(x, y, z);
    parent.add(o);
    return o;
  }

  // Everything that moves when parts are pulled apart: [object, base position, offset].
  const movers = [];
  function place(obj, parent, pos, offset) {
    obj.position.copy(pos);
    parent.add(obj);
    movers.push({ obj, base: pos.clone(), off: offset || new THREE.Vector3() });
    return obj;
  }
  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  // An SG90 servo seen from its shaft side: body centred on the mounting cut-out,
  // flange against the back face (z = 0), shaft pointing out of the front.
  function servo(cx, cy, shaftDx) {
    const g = new THREE.Group();
    g.add(box(22.5, 12, 22.7, M.servo, cx, cy, -18.3 + 22.7 / 2));
    g.add(box(32, 12, 2.5, M.servo, cx, cy, -1.25));
    g.add(cyl(2.4, 4, M.white, cx + shaftDx, cy, 6.4, "z"));
    g.add(box(4, 3, 30, M.dark, cx - 12, cy - 3, -40));
    return g;
  }

  // ------------------------------------------------------------------ the scene
  const groups = {};
  const labels = [];
  function label(text, obj, steps) {
    const el = document.createElement("div");
    el.className = "tag";
    el.textContent = text;
    $("labels").appendChild(el);
    labels.push({ el, obj, steps });
  }

  // Booth: table, floor, person, laptop, fan
  function buildBooth() {
    const g = new THREE.Group();
    g.add(box(1800, 30, 750, M.table, 0, -15, 0));
    [[-860, -340], [860, -340], [-860, 340], [860, 340]].forEach(([x, z]) => g.add(box(40, 720, 40, M.table, x, -390, z)));
    grid = new THREE.GridHelper(4200, 42);
    grid.position.y = -750;
    g.add(grid);
    const person = new THREE.Group();
    person.add(cyl(150, 1350, M.person, 0, -750 + 675, 0));
    person.add(new THREE.Mesh(new THREE.SphereGeometry(115, 24, 16), M.person));
    person.children[1].position.set(0, -750 + 1350 + 115, 0);
    person.position.set(0, 0, 560);
    g.add(person);
    const mark = new THREE.Mesh(new THREE.RingGeometry(190, 215, 48), M.dark);
    mark.rotation.x = -Math.PI / 2;
    mark.position.set(0, -749, 560);
    g.add(mark);
    const laptop = new THREE.Group();
    laptop.add(box(340, 18, 240, M.dark, 0, 9, 0));
    const screen = box(340, 230, 6, M.dark, 0, 115, -120);
    screen.rotation.x = -0.25;
    laptop.add(screen);
    laptop.position.set(520, 0, -150);
    g.add(laptop);
    const fan = new THREE.Group();
    fan.add(cyl(110, 20, M.white, 0, 10, 0));
    fan.add(cyl(12, 260, M.white, 0, 140, 0));
    const ring = new THREE.Mesh(new THREE.TorusGeometry(130, 9, 12, 48), M.white);
    ring.position.set(0, 300, 0);
    fan.add(ring);
    fan.add(cyl(30, 50, M.white, 0, 300, -10, "z"));
    fan.position.set(-560, 0, -170);
    g.add(fan);
    g.add(dashed([V(-700, 345, 252), V(700, 345, 252)], M.radio));
    g.add(dashed([V(-688, 362, 270), V(-560, 300, -150)], M.ir));
    scene.add(g);
    groups.booth = g;
    label("Judge stands here", anchor(g, 0, 860, 560), ["booth"]);
    label("Radio path, 1.4 m", anchor(g, -380, 350, 252), ["booth"]);
    label("Fan or TV with a remote", anchor(g, -560, 440, -170), ["booth"]);
    label("Laptop", anchor(g, 520, 250, -200), ["booth"]);
  }

  // One stand: mast + two feet crossing it.
  function buildStand(name, x, extras) {
    const g = new THREE.Group();
    g.position.set(x, 0, 250);
    place(inPlane(cutPart("mast", 5), "XY"), g, V(-70, 0, -2.5), V(0, 140, 0));
    [-58, 58].forEach((sx) => place(inPlane(cutPart("foot", 5), "ZY"), g, V(sx + 2.5, 0, -85), V(sx < 0 ? -90 : 90, 0, 0)));
    extras(g);
    scene.add(g);
    groups[name] = g;
    return g;
  }

  function beaconExtras(g) {
    const top = new THREE.Group();
    top.add(box(46, 35, 8.5, M.white, 0, 0, 0));
    top.add(box(15, 20, 1.6, M.pcb, -12, 14, 5));
    top.add(box(6, 7, 6, M.dark, -12, 20, 8.5));
    top.add(box(15, 18, 1.6, M.pcb, 12, 13, 5));
    top.add(cyl(2.5, 9, M.acrylic, 12, 26, 9, "z"));
    place(top, g, V(0, 345, 2.5 + 4.25), V(0, 0, 70));
    const esp = new THREE.Group();
    esp.add(box(26, 69, 1.6, M.pcb, 0, 0, 0));
    esp.add(box(18, 25, 3, M.metal, 0, 22, 2.3));
    place(esp, g, V(0, 270, 3.4), V(0, 0, 45));
    label("Beacon board", anchor(g, 0, 300, 10), ["booth", "stands"]);
    label("IR LED and receiver", anchor(g, 0, 380, 15), ["stands"]);
  }

  function sensorExtras(g) {
    const bx = new THREE.Group();
    place(inPlane(cutPart("box_base", 5), "XZ"), bx, V(0, 0, 70), V(0, -40, 0));
    place(inPlane(cutPart("box_lid", 5), "XZ"), bx, V(0, 45, 70), V(0, 70, 0));
    place(inPlane(cutPart("box_front", 5), "XY"), bx, V(0, 0, 65), V(0, 0, 70));
    place(inPlane(cutPart("box_back", 5), "XY"), bx, V(0, 0, 0), V(0, 0, -25));
    place(inPlane(cutPart("box_end", 5), "ZY"), bx, V(5, 0, 0), V(-60, 0, 0));
    place(inPlane(cutPart("box_end_notch", 5), "ZY"), bx, V(110, 0, 0), V(60, 0, 0));
    const esp = new THREE.Group();
    esp.add(box(69, 1.6, 26, M.pcb, 0, 0, 0));
    esp.add(box(18, 3, 25, M.metal, 22, 2.3, 0));
    place(esp, bx, V(55, 12, 35), V(0, 20, 30));
    const usb = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(112, 3, 35), V(140, -10, 30), V(150, -150, 20), V(120, -320, 10)]), 40, 2.2, 8, false), M.dark);
    bx.add(usb);
    g.add(bx);
    bx.position.set(-55, 320, 2.5);
    label("Sealed sensor box", anchor(bx, 55, 60, 35), ["booth", "box"]);
    label("RIPPLE wall faces out", anchor(bx, 55, 25, 72), ["box"]);
    label("USB notch end", anchor(bx, 112, 10, 35), ["box"]);
    label("Lid lifts off", anchor(bx, 55, 52, 35), ["box"]);
  }

  // The model room: base stack, panel with its parts, sign with LEDs, room board behind.
  let needle, flap, lamps = [], panelLabel;
  function buildModel() {
    const g = new THREE.Group();
    g.position.set(0, 0, -40);
    const base = new THREE.Group();
    place(inPlane(cutPart("bottom_plate", 5), "XZ"), base, V(-105, 0, 80), V(0, 0, 0));
    [1, 2, 3].forEach((i) => place(inPlane(cutPart("frame", 5), "XZ"), base, V(-105, 5 * i, 80), V(0, 32 * i, 0)));
    place(inPlane(cutPart("top_plate", 5), "XZ"), base, V(-105, 20, 80), V(0, 132, 0));
    g.add(base);

    // LEDs lying in the channel, shining up into the sign's bottom edge
    [-45, 45].forEach((x) => {
      const led = new THREE.Group();
      led.add(box(20, 1.6, 15, M.pcb, 0, 0.8, 0));
      led.add(cyl(2.5, 6, ledMat, 0, 4.6, 0));
      place(led, g, V(x, 5, 8), V(0, 16, 0));
    });

    // Instrument panel (front slot, 20 mm from the front edge)
    const pa = new THREE.Group();
    pa.add(inPlane(cutPart("panel", 5), "XY"));
    const sv = PARTS.panel.servo;
    const gauge = servo(sv[0], sv[1], 5.4);
    place(gauge, pa, V(0, 0, 0), V(0, 0, -60));
    needle = new THREE.Group();
    needle.position.set(sv[0] + 5.4, sv[1], 0);
    const nm = inPlane(cutPart("needle", 3, true), "XY");
    nm.position.set(-4.5, -4.5, 0);
    needle.add(nm);
    needle.add(box(20, 4, 1.5, M.white, 6, 0, -1.6));
    place(needle, pa, V(sv[0] + 5.4, sv[1], 9), V(0, 0, 45));
    const en = PARTS.panel.encoder[0];
    const enc = new THREE.Group();
    enc.add(box(26, 19, 1.6, M.pcb, en[0], en[1] - 2, -8));
    enc.add(box(12, 12, 6.5, M.metal, en[0], en[1], -3.3));
    enc.add(cyl(3, 18, M.metal, en[0], en[1], 6, "z"));
    place(enc, pa, V(0, 0, 0), V(0, 0, -40));
    const knob = cyl(8, 14, M.dark, 0, 0, 0, "z");
    place(knob, pa, V(en[0], en[1], 15), V(0, 0, 35));
    PARTS.panel.lamps.forEach((p, i) => {
      const lamp = new THREE.Group();
      lamp.add(cyl(2.5, 6, lampMats[i], 0, 0, 0, "z"));
      const dome = new THREE.Mesh(new THREE.SphereGeometry(2.5, 16, 10), lampMats[i]);
      dome.position.z = 3;
      lamp.add(dome);
      place(lamp, pa, V(p[0], p[1], 5), V(0, 0, 30));
      lamps.push(lamp);
    });
    place(pa, g, V(-90, 20, 57.5), V(0, 230, 70));

    // Acrylic sign (back slot, 72 mm from the front edge) with the louvre servo and flap
    const sa = new THREE.Group();
    sa.add(inPlane(cutPart("sign", 3, true), "XY"));
    const ss = PARTS.sign.servo;
    place(servo(ss[0], ss[1], 5.4), sa, V(0, 0, 0), V(0, 0, -55));
    flap = new THREE.Group();
    const fm = inPlane(cutPart("flap", 3, true), "XY");
    fm.position.set(-5, -5, 0);
    flap.add(fm);
    place(flap, sa, V(ss[0] + 5.4, ss[1], 8.5), V(0, 0, 45));
    place(sa, g, V(-90, 20, 6.5), V(0, 270, 0));

    // Room board behind the base, wires from the base's back notch
    const rb = new THREE.Group();
    rb.add(box(46, 8.5, 35, M.white, -26, 4.25, 0));
    rb.add(box(46, 8.5, 35, M.white, 26, 4.25, 0));
    rb.add(box(69, 1.6, 26, M.pcb, -14, 10, 0));
    rb.add(box(18, 3, 25, M.metal, -40, 12, 0));
    place(rb, g, V(0, 0, -95), V(0, 30, -90));
    M.wire.forEach((mat, i) => {
      const x = -6 + i * 2.4;
      const curve = new THREE.CatmullRomCurve3([V(x, 12, -19), V(x, 14, -40), V(x * 3, 18, -70), V(-30 + i * 9, 10, -88)]);
      g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.9, 6, false), mat));
    });
    scene.add(g);
    groups.model = g;
    groups.base = base;
    groups.panel = pa;
    groups.sign = sa;
    groups.roomboard = rb;

    label("Model room", anchor(g, 0, 240, 40), ["booth"]);
    label("Base: plate, 3 frames, top plate", anchor(base, 0, 26, 30), ["base"]);
    label("Instrument panel (front slot)", anchor(pa, 90, 92, 5), ["base", "panel"]);
    label("Acrylic sign (back slot)", anchor(sa, 90, 137, 3), ["base", "sign"]);
    label("Gauge servo from behind", anchor(gauge, sv[0], sv[1] + 8, -20), ["panel"]);
    label("Needle on the horn", anchor(needle, 20, 6, 4), ["panel"]);
    label("Knob", anchor(knob, 0, 10, 0), ["panel"]);
    label("Lamps: MOTION SOUND SHAKE NEAR RIPPLE", anchor(pa, 134, 80, 8), ["panel"]);
    label("Louvre servo + flap", anchor(sa, ss[0], ss[1] + 10, 6), ["sign"]);
    label("RGB LEDs in the channel", anchor(g, 0, 10, 8), ["sign", "base"]);
    label("Room board", anchor(rb, 0, 16, 0), ["roomboard"]);
    label("Wires out of the back notch", anchor(g, 0, 16, -30), ["roomboard"]);
  }

  // ------------------------------------------------------------------ steps
  const STEPS = [
    { id: "booth", n: "", title: "Whole booth", show: ["booth", "beacon", "sensor", "model"], dir: [0.85, 0.75, 0.55], focus: ["booth"], fitScale: 0.5, explode: 0,
      text: "The beacon and the sensor stand at the two front corners of the table, about 1.4 m apart. The judge stands between them. The model room is in the middle.",
      items: ["Tape both stands' feet to the table so they never move.", "Keep presenters at least 1 m off the radio path.", "Point the beacon's IR LED at the fan or TV, under a metre away."] },
    { id: "stands", n: "1", title: "Stands", show: ["beacon"], dir: [0.8, 0.45, 1], explode: 0.6,
      text: "A T-shaped mast and two feet. The slots cross each other, so nothing needs glue.",
      items: ["Turn a foot so its slot faces up.", "Lower the mast onto it so the slots cross, at one end of the wide bottom.", "Do the same with the second foot at the other end.", "Stick the breadboard on the top of the mast."] },
    { id: "base", n: "2", title: "Base stack", show: ["model"], dir: [0.9, 0.7, 1], explode: 0.55,
      text: "Bottom plate, three frames (notches at the back), top plate. Glue the layers; keep the slots clear.",
      items: ["Plain plate at the bottom.", "Three frames, small wire notch at the back.", "Top plate: thick slot at the front, thin slot at the back.", "Glue through the corner holes."] },
    { id: "sign", n: "3", title: "Sign and LEDs", show: ["model"], dir: [0.5, 0.35, 1], explode: 0.45,
      text: "The LEDs shine up into the acrylic's bottom edge, so the engraved room glows.",
      items: ["Lay two RGB modules in the channel, LEDs up.", "Wires out through the back notch.", "Louvre servo through the sign's rectangle from behind, flap on its horn.", "Drop the sign into the thin back slot."] },
    { id: "panel", n: "4", title: "Instrument panel", show: ["model"], dir: [0.25, 0.2, 1], explode: 0.5,
      text: "Gauge servo from behind, needle on its horn, knob, and five lamps.",
      items: ["Servo into its rectangle from behind.", "Needle on the horn once the servo is parked at CALM.", "Encoder shaft through the round hole, nut on.", "Five LEDs from behind, short legs to one ground.", "Drop the panel into the thick front slot."] },
    { id: "box", n: "5", title: "Sensor box", show: ["sensor"], dir: [0.9, 0.55, 1], explode: 0.6,
      text: "A closed box: no lens, no opening. Only the USB cable comes out.",
      items: ["Walls onto the base, engraved wall facing out.", "Notch wall is an end wall, notch at the bottom.", "Board inside, cable out through the notch.", "Lid on without glue."] },
    { id: "roomboard", n: "6", title: "Room board", show: ["model"], dir: [-0.6, 0.8, -1], explode: 0.3,
      text: "The room board and its breadboards sit behind the base. All the model's wires leave through the back notch.",
      items: ["Board on one mini breadboard, shared power rows on the other.", "Pin map in the build book.", "Unplug USB before moving a wire."] },
  ];
  const STEP_FOCUS = { booth: null, stands: "beacon", base: "model", sign: "sign", panel: "panel", box: "sensor", roomboard: "roomboard" };
  let current = STEPS[0];

  function renderSteps() {
    const wrap = $("steps");
    STEPS.forEach((s, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.step = s.id;
      if (i === 0) b.className = "wide";
      b.innerHTML = (s.n ? '<span class="n"></span>' : "") + "<span></span>";
      if (s.n) b.querySelector(".n").textContent = s.n;
      b.lastChild.textContent = s.title;
      b.addEventListener("click", () => selectStep(s));
      wrap.appendChild(b);
    });
  }

  function renderInfo(s) {
    const info = $("info");
    info.textContent = "";
    const h = document.createElement("h3");
    h.textContent = (s.n ? s.n + ". " : "") + s.title;
    const p = document.createElement("p");
    p.textContent = s.text;
    const ol = document.createElement("ol");
    s.items.forEach((t) => {
      const li = document.createElement("li");
      li.textContent = t;
      ol.appendChild(li);
    });
    info.append(h, p, ol);
  }

  // ------------------------------------------------------------------ camera
  let flight = null;
  function frame(s, instant) {
    const target = s.id === "booth" ? groups.booth : groups[STEP_FOCUS[s.id]];
    let boxW;
    if (s.id === "booth") {
      boxW = new THREE.Box3(V(-900, -750, -375), V(900, 900, 700));
    } else if (s.id === "box") {
      boxW = new THREE.Box3().setFromObject(groups.sensor.children[groups.sensor.children.length - 1]);
    } else if (s.id === "stands") {
      boxW = new THREE.Box3().setFromObject(groups.beacon);
    } else {
      boxW = new THREE.Box3().setFromObject(target);
    }
    const c = boxW.getCenter(new THREE.Vector3());
    const size = boxW.getSize(new THREE.Vector3()).length();
    const dist = (size * (s.fitScale || 0.85)) / Math.tan((camera.fov * Math.PI) / 360);
    const dir = new THREE.Vector3(...s.dir).normalize();
    const to = c.clone().add(dir.multiplyScalar(dist));
    if (instant || reduceMotion) {
      camera.position.copy(to);
      controls.target.copy(c);
      flight = null;
    } else {
      flight = { t: 0, fromP: camera.position.clone(), fromT: controls.target.clone(), toP: to, toT: c };
    }
  }

  function selectStep(s) {
    current = s;
    document.querySelectorAll("#steps button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.step === s.id)));
    ["booth", "beacon", "sensor", "model"].forEach((k) => (groups[k].visible = s.show.includes(k) || s.id === "booth"));
    groups.booth.visible = s.id === "booth";
    setExplode(s.explode);
    renderInfo(s);
    frame(s, false);
  }

  // ------------------------------------------------------------------ explode and state
  let explodeT = 0;
  function setExplode(t) {
    explodeT = t;
    $("explode").value = String(Math.round(t * 100));
    $("explode-v").textContent = Math.round(t * 100) + "%";
    movers.forEach((m) => m.obj.position.copy(m.base).addScaledVector(m.off, t));
  }
  $("explode").addEventListener("input", (e) => setExplode(Number(e.target.value) / 100));

  let state = "still";
  function updateState(s) {
    state = s;
    const on = s !== "empty";
    ledMat.emissiveIntensity = on ? 1.2 : 0;
    M.frost.color.set(on ? css("--frost-on") : css("--frost"));
    const lampOn = s === "moving" ? [1, 1, 1, 0, 1] : s === "still" ? [0, 0, 0, 0, 1] : [0, 0, 0, 0, 0];
    lampMats.forEach((m, i) => { m.emissiveIntensity = lampOn[i] ? 1.4 : 0; m.opacity = lampOn[i] ? 1 : 0.45; });
    document.querySelectorAll("#state button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.state === s)));
  }
  document.querySelectorAll("#state button").forEach((b) => b.addEventListener("click", () => updateState(b.dataset.state)));

  // ------------------------------------------------------------------ loop
  const tmp = new THREE.Vector3();
  function placeLabels() {
    const w = viewport.clientWidth, h = viewport.clientHeight;
    labels.forEach((l) => {
      const visible = l.steps.includes(current.id) && isShown(l.obj);
      if (!visible) { l.el.hidden = true; return; }
      l.obj.getWorldPosition(tmp);
      tmp.project(camera);
      if (tmp.z > 1 || Math.abs(tmp.x) > 1.1 || Math.abs(tmp.y) > 1.1) { l.el.hidden = true; return; }
      l.el.hidden = false;
      l.el.style.transform = `translate(${((tmp.x + 1) / 2) * w}px, ${((1 - tmp.y) / 2) * h}px) translate(-50%, -100%)`;
    });
  }
  function isShown(o) {
    for (let p = o; p; p = p.parent) if (!p.visible) return false;
    return true;
  }

  function resize() {
    const w = viewport.clientWidth, h = viewport.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(h, 1);
    camera.updateProjectionMatrix();
  }

  const clock = new THREE.Clock();
  function tick() {
    const dt = clock.getDelta();
    const t = clock.elapsedTime;
    if (flight) {
      flight.t = Math.min(1, flight.t + dt / 0.7);
      const k = 1 - Math.pow(1 - flight.t, 3);
      camera.position.lerpVectors(flight.fromP, flight.toP, k);
      controls.target.lerpVectors(flight.fromT, flight.toT, k);
      if (flight.t >= 1) flight = null;
    }
    const wobble = reduceMotion ? 0 : Math.sin(t * 7) * 0.12 + Math.sin(t * 2.3) * 0.08;
    const needleAngle = state === "moving" ? 0.7 + wobble : state === "still" ? 2.45 + (reduceMotion ? 0 : Math.sin(t * 1.5) * 0.04) : 2.75;
    needle.rotation.z = needleAngle;
    flap.rotation.z = state === "empty" ? -Math.PI / 2 : -Math.PI / 2 + 0.9;
    controls.update();
    placeLabels();
    renderer.render(scene, camera);
    requestAnimationFrame(tick);
  }

  // ------------------------------------------------------------------ start
  buildBooth();
  buildStand("beacon", -700, beaconExtras);
  buildStand("sensor", 700, sensorExtras);
  buildModel();
  applyTheme();
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", applyTheme);
  new MutationObserver(applyTheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  renderSteps();
  new ResizeObserver(resize).observe(viewport);
  resize();
  selectStep(STEPS[0]);
  frame(STEPS[0], true);
  updateState("still");
  tick();
})();
