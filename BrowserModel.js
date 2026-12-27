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
