// Pure collection filtering and grouping shared by the grid and list.
function visibleRows(rows, preferences, filter, query, family, hand) {
    const search = query.trim().toLowerCase()
    let filtered = rows.filter(row => {
        if (filter === "installed" && row.status !== "installed") return false
        if (filter === "discover" && (!row.curated || row.status === "installed")) return false
        if (filter === "favorites" && !preferences.favorites.includes(row.key)) return false
        if (filter === "recent" && !preferences.recent.includes(row.key)) return false
        if (family && row.family !== family) return false
        if (family && hand === "left" && !row.leftHanded) return false
        if (family && hand === "right" && row.leftHanded) return false
        const terms = [row.label, row.key, row.family, row.leftHanded ? "left handed" : ""].join(" ").toLowerCase()
        return !search || terms.includes(search)
    })
    if (filter === "recent")
        filtered.sort((a, b) => preferences.recent.indexOf(a.key) - preferences.recent.indexOf(b.key))
    if (search || family || filter === "favorites" || filter === "recent")
        return filtered

    // A family tile represents only variants available in the selected filter.
    const groups = new Map()
    for (const row of filtered) {
        if (row.family) {
            if (!groups.has(row.family)) groups.set(row.family, [])
            groups.get(row.family).push(row)
        }
    }
    const result = []
    const seen = new Set()
    for (const row of filtered) {
        const members = groups.get(row.family) || []
        if (members.length < 2) {
            result.push(row)
        } else if (!seen.has(row.family)) {
            seen.add(row.family)
            const representative = members.find(item => item.current && item.images.length)
                || members.find(item => item.images.length && !item.leftHanded)
                || members.find(item => item.images.length) || members[0]
            result.push({
                key: "family:" + row.family,
                label: row.family,
                family: row.family,
                variants: members.length,
                images: representative.images,
                status: representative.status,
                groupStatus: members.every(item => item.status === members[0].status) ? members[0].status : "",
                current: members.some(item => item.current),
                leftHanded: false
            })
        }
    }
    return result
}

// Families with one colourway for each Omarchy theme, named after the theme's folder. Mirrors library.py.
var matchFamilies = {"Tint": "Tint", "Tint Arc": "Tint-Arc", "Tint Tail": "Tint-Tail"}
function matchFamilyNames() { return Object.keys(matchFamilies) }

// The curated cursor of a family that is drawn in the colours of one Omarchy theme, or null.
function matchCursor(rows, family, slug, left) {
    const prefix = matchFamilies[family]
    if (!prefix) return null
    const wanted = (prefix + "-" + slug + (left ? "-left" : "")).toLowerCase()
    // A theme folder called "arc-nord" must not reach another family, nor "nord-left" the other hand.
    return rows.find(row => row.curated && row.key.toLowerCase() === wanted
        && row.family === family && row.leftHanded === left) || null
}

// What matching every Omarchy theme with one family would do, worked out before anything is changed.
function matchPlan(rows, themes, mappings, family, left, size) {
    const plan = {themes: 0, downloads: 0, megabytes: 0, replaced: 0, unmatched: []}
    if (!matchFamilies[family]) return plan
    const members = rows.filter(row => row.family === family)
    for (const slug of themes) {
        const row = matchCursor(members, family, slug, left)
        if (!row) { plan.unmatched.push(slug); continue }
        plan.themes++
        if (row.status === "download") plan.downloads++
        const existing = mappings["theme:" + slug]
        if (existing && (existing.theme !== row.key || existing.size !== size)) plan.replaced++
    }
    // A Tint theme is about 0.36 MB to download.
    plan.megabytes = plan.downloads ? Math.max(1, Math.round(plan.downloads * 0.36)) : 0
    return plan
}
