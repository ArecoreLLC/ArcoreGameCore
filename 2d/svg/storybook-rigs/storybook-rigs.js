(() => {
  "use strict";
  const fourLegs = ["fore-near", "fore-far", "hind-near", "hind-far"];
  const limbs = {
    quadruped: ["tail", ...fourLegs],
    reptile: ["tail", ...fourLegs],
    winged: ["tail", "wing-near", "wing-far"],
    serpent: ["segment-1", "segment-2", "segment-3"],
  };
  const speeds = {idle: 0.52, move: 1.45, search: 0.85};

  function sample(rig, motion, seconds, transform) {
    if (!Object.hasOwn(limbs, rig)) throw Error("Unknown rig: " + rig);
    if (!Object.hasOwn(speeds, motion) || !Number.isFinite(seconds)) throw Error("Invalid motion or time");
    const t = seconds * Math.PI * 2 * speeds[motion];
    const wave = Math.sin(t), stride = motion === "move", seeking = motion === "search";
    const dip = (1 - Math.cos(t)) / 2;
    transform("head", seeking ? 13 * dip - 2 : 2 * wave, seeking ? 2 * dip : 0, seeking ? 2 * dip : 0);
    transform("body", 0, 0, stride ? -2 * Math.abs(wave) : 0.7 * wave);
    if (rig === "serpent") {
      limbs.serpent.forEach((name, i) => transform(name, (stride ? 10 : 4) * Math.sin(t - 0.7 * i)));
    } else if (rig === "winged") {
      transform("body", -2 * wave, 0, stride ? -4 - 3 * wave : 0.7 * wave);
      transform("wing-near", (stride ? 32 : 3) * wave);
      transform("wing-far", (stride ? 29 : 2) * Math.sin(t + 0.13));
      transform("tail", 5 * wave);
    } else {
      const slow = rig === "reptile";
      transform("body", slow ? 2 * wave : 0, 0, stride ? -(slow ? 0.6 : 2.5) * Math.abs(wave) : 0.6 * wave);
      transform("tail", (slow ? 9 : 6) * Math.sin(t - 0.4));
      fourLegs.forEach((name, i) => {
        const diagonal = i === 0 || i === 3 ? wave : -wave;
        const reach = seeking && name === "fore-near";
        transform(name, stride ? (slow ? 10 : 17) * diagonal : reach ? -15 * dip : 0,
                  stride && slow ? 2 * diagonal : 0, reach ? -dip : 0);
      });
    }
  }

  function bind(svg) {
    const rig = svg.dataset.rig;
    if (!Object.hasOwn(limbs, rig)) throw Error("Unknown rig: " + rig);
    const parts = new Map();
    for (const group of svg.querySelectorAll("[data-joint]")) {
      const name = group.dataset.joint;
      const pivot = (group.dataset.pivot || "").trim().split(/\s+/).map(Number);
      if (parts.has(name) || pivot.length !== 2 || !pivot.every(Number.isFinite) || group.hasAttribute("transform")) {
        throw Error("Invalid joint or pivot: " + name);
      }
      parts.set(name, {group, pivot: pivot.join(" ")});
    }
    for (const name of ["body", "head", ...limbs[rig]]) {
      if (!parts.has(name)) throw Error(rig + " missing " + name);
    }
    function transform(name, angle, x = 0, y = 0) {
      const {group, pivot} = parts.get(name);
      group.setAttribute("transform", `translate(${x} ${y}) rotate(${angle} ${pivot})`);
    }
    function reset() {
      for (const {group} of parts.values()) group.removeAttribute("transform");
    }
    const pose = (motion, seconds) => sample(rig, motion, seconds, transform);
    return {pose, reset};
  }
  globalThis.StorybookRigs = Object.freeze({bind, sample, speeds: Object.freeze(speeds)});
})();
