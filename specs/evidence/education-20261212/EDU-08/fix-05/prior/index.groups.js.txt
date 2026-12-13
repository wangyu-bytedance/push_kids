// One instance per active family, child and filter. Only the active book accepts its ticket.
function mistakeBook(groupBy, filters = {}) {
  const query = { group_by:groupBy, limit:20 };
  for (const key of ["subject_id","concept_id","unmatched","review_state","from","to"]) {
    if (filters[key]) query[key] = filters[key];
  }
  let cursor, snapshot, pending;
  return {
    rows:[], total:0,
    matches(page) { return snapshot === page.snapshot && this.total === page.total_questions; },
    start() {
      if (pending || cursor === null || (query.unmatched && query.concept_id)) return null;
      pending = { ...query };
      if (cursor) pending.cursor = cursor;
      return pending;
    },
    finish(request, page) {
      if (!pending || request !== pending) return false;
      pending = null;
      if (!page || (snapshot && !this.matches(page)) ||
          (cursor && cursor === page.next_cursor)) return false;
      const rows = this.rows.length + page.items.length > 100 ? [] : this.rows.slice();
      for (const item of page.items) {
        if (rows.some(r=>r.mistake_id === item.mistake_id && r.group_id === item.group_id)) return false;
        const previous = rows[rows.length - 1];
        const fallback = groupBy === "knowledge" ? (item.group_id ? "知识点" : "未匹配") : null;
        const heading = previous?.group_id === item.group_id ? null : item.group_name || fallback;
        rows.push({ ...item, heading });
      }
      this.rows = rows;
      this.total = page.total_questions;
      snapshot = page.snapshot;
      cursor = page.next_cursor;
      return true;
    }
  };
}

module.exports = { mistakeBook };
