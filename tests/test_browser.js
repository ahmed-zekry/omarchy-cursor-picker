// Exercise the same collection rules used by both QML views.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname, "../BrowserModel.js"), "utf8"), context);
const { visibleRows, matchPlan } = context;
const makeRow = (key, options) => ({
    key, label: key, current: false, family: "", status: "installed",
    images: ["file:///tmp/preview.png"], curated: true, leftHanded: false,
    ...options
});
const rows = [
    makeRow("Ice", {family: "Bibata", current: true}),
    makeRow("Ice-Right", {family: "Bibata", leftHanded: true, status: "download", images: []}),
    makeRow("Amber", {family: "Bibata", status: "offline"}),
    makeRow("Hackneyed", {curated: true}),
    makeRow("Example", {curated: false})
];
const preferences = {favorites: ["Ice-Right", "Hackneyed"], recent: ["Hackneyed", "Ice"]};
const read = (filter = "all", query = "", family = "", hand = "all") =>
    JSON.parse(JSON.stringify(visibleRows(rows, preferences, filter, query, family, hand)));

assert.equal(read()[0].key, "family:Bibata");
assert.equal(read()[0].variants, 3);
assert.equal(read()[0].current, true);
assert.equal(read()[0].groupStatus, "");
const missing = rows.slice(0, 3).map(row => ({...row, status: "download", current: false}));
assert.equal(visibleRows(missing, preferences, "all", "", "", "all")[0].groupStatus, "download");
assert.deepEqual(read("all", "ice").map(row => row.key), ["Ice", "Ice-Right"]);
assert.deepEqual(read("all", "", "Bibata", "left").map(row => row.key), ["Ice-Right"]);
assert.deepEqual(read("all", "", "Bibata", "right").map(row => row.key), ["Ice", "Amber"]);
assert.deepEqual(read("installed").map(row => row.key), ["Ice", "Hackneyed", "Example"]);
assert.equal(read("discover")[0].variants, 2);
assert.deepEqual(read("favorites").map(row => row.key), ["Ice-Right", "Hackneyed"]);
assert.deepEqual(read("recent").map(row => row.key), ["Hackneyed", "Ice"]);
assert.equal(read("all", "<img src=x>").length, 0);
const tint = [
    makeRow("Tint-Arc-Nord", {family: "Tint Arc"}),
    makeRow("Tint-Arc-Nord-Left", {family: "Tint Arc", leftHanded: true, status: "download"}),
    makeRow("Tint-Arc-Tokyo-Night", {family: "Tint Arc", status: "download"}),
    makeRow("Tint-Arc-Gruvbox", {family: "Tint Arc", status: "offline"}),
    makeRow("Tint-Arc-Mine", {family: "Tint Arc", curated: false}),
    makeRow("Tint-Nord", {family: "Tint"})
];
const themes = ["nord", "tokyo-night", "gruvbox", "mine", "summer-night"];
assert.equal(matchPlan(tint, ["arc-nord", "nord-left"], {}, "Tint", false, 32).themes, 0);
assert.equal(matchPlan(tint, ["nord-left"], {}, "Tint Arc", false, 32).themes, 0);
const mappings = {"theme:nord": {theme: "Tint-Arc-Nord", size: 32}, "theme:gruvbox": {theme: "Hackneyed", size: 32},
                  "theme:mine": {theme: "Hackneyed", size: 24}, "mode:dark": {theme: "Hackneyed", size: 24}};
const plan = (family, left, size = 32) => JSON.parse(JSON.stringify(matchPlan(tint, themes, mappings, family, left, size)));
assert.deepEqual(plan("Tint Arc", false), {themes: 3, downloads: 1, megabytes: 1, replaced: 1, unmatched: ["mine", "summer-night"]});
assert.equal(plan("Tint Arc", false, 24).replaced, 2);
assert.deepEqual(plan("Tint Arc", true), {themes: 1, downloads: 1, megabytes: 1, replaced: 1, unmatched: ["tokyo-night", "gruvbox", "mine", "summer-night"]});
assert.deepEqual(plan("Tint", false), {themes: 1, downloads: 0, megabytes: 0, replaced: 1, unmatched: ["tokyo-night", "gruvbox", "mine", "summer-night"]});
assert.deepEqual(plan("Bibata", false), {themes: 0, downloads: 0, megabytes: 0, replaced: 0, unmatched: []});
console.log("20 browser model checks passed");
