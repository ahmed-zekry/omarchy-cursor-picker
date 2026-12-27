// Exercise the same collection rules used by both QML views.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname, "../BrowserModel.js"), "utf8"), context);
const { visibleRows } = context;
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
console.log("13 browser model checks passed");
