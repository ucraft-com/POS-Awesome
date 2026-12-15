"""Permission-filtered company-wide pages for Invoice Management."""

import frappe
from frappe import _
from frappe.utils import cint, flt, get_time, getdate

from posawesome.posawesome.api.pos_access import (
    get_authorized_pos_profile,
    require_pos_supervisor_or_manager,
)
from posawesome.posawesome.api.submitted_invoice_edits import list_submitted_invoices

PAGE_SIZE = 25
ORDER = "posting_date desc, posting_time desc, modified desc, name desc"
SEARCH_FIELDS = (
    "name",
    "customer",
    "customer_name",
    "return_against",
    "status",
    "pos_profile",
    "owner",
    "modified_by",
)
FIELDS = [
    *SEARCH_FIELDS,
    "posting_date",
    "posting_time",
    "grand_total",
    "paid_amount",
    "outstanding_amount",
    "currency",
    "change_amount",
    "due_date",
]
SUMS = {
    "gross": "grand_total",
    "paid": "paid_amount",
    "change_return": "change_amount",
    "outstanding": "outstanding_amount",
}


def _aggregate(function, field, alias):
    if cint(frappe.__version__.split(".")[0]) < 16:
        return f"{function}({field}) as {alias}"
    return {function: field, "as": alias}


def _groups(doctype, filters, search, tab):
    fields = [_aggregate("COUNT", "name", "row_count")]
    if search:
        # A unique search hit can be hydrated by primary key without a second LIKE scan.
        fields.append(_aggregate("MIN", "name", "first_name"))
    if tab != "returns":
        fields.extend(_aggregate("SUM", field, alias) for alias, field in SUMS.items())
    if tab == "partial":
        fields.extend(["status", "due_date"])
    return frappe.get_list(
        doctype,
        filters=filters,
        or_filters=search,
        fields=fields,
        order_by="",
        group_by="status, due_date" if tab == "partial" else None,
        limit_page_length=0,
    )


def _status_counts(groups):
    today = getdate()
    counts = dict(all=0, partial=0, unpaid=0, overdue=0)
    for row in groups:
        count = row.row_count
        counts["all"] += count
        if row.status == "Partly Paid":
            counts["partial"] += count
        if row.status == "Unpaid":
            counts["unpaid"] += count
        if "overdue" in (row.status or "").lower() or (row.due_date and getdate(row.due_date) < today):
            counts["overdue"] += count
    return counts


def _page_rows(counts, filters, search, offset, unique_name):
    total = sum(counts.values())
    if not total:
        return []
    if unique_name:
        dt = next(dt for dt, count in counts.items() if count)
        return list_submitted_invoices(
            doctype=dt, filters={**filters, "name": unique_name}, fields=FIELDS, limit_page_length=1
        )

    # Seek from the nearer end, including a possibly short final page.
    size = min(PAGE_SIZE, total - offset)
    backwards = total - offset - size < offset
    if backwards:
        offset = total - offset - size

    # Merge narrow keys only. Even if every other invoice precedes this source,
    # keys before 'start' cannot appear on the requested page.
    keys = []
    skipped = 0
    for doctype, count in counts.items():
        start = max(0, offset - (total - count))
        skipped += start
        if start >= count:
            continue
        rows = frappe.get_list(
            doctype,
            filters=filters,
            or_filters=search,
            fields=["name", "posting_date", "posting_time", "modified"],
            order_by=ORDER.replace("desc", "asc") if backwards else ORDER,
            limit_start=start,
            limit_page_length=offset + size - start,
        )
        keys.extend((row, doctype) for row in rows)
    if len(counts) > 1:
        keys.sort(
            key=lambda pair: (
                pair[0].posting_date,
                get_time(pair[0].posting_time or "00:00:00"),
                pair[0].modified,
                pair[0].name,
                pair[1],
            ),
            reverse=not backwards,
        )
        offset -= skipped
        keys = keys[offset : offset + size]
    if backwards:
        keys.reverse()

    documents = {}
    for doctype in counts:
        names = [row.name for row, source in keys if source == doctype]
        if names:
            rows = list_submitted_invoices(
                doctype=doctype,
                filters={**filters, "name": ["in", names]},
                fields=FIELDS,
                limit_page_length=PAGE_SIZE,
            )
            documents.update({(doctype, row.name): row for row in rows})
    return [documents[(dt, row.name)] for row, dt in keys if (dt, row.name) in documents]


@frappe.whitelist()
def list_invoice_page(
    pos_profile,
    company,
    tab="history",
    search="",
    status="All",
    from_date=None,
    to_date=None,
    customer=None,
    page=1,
):
    require_pos_supervisor_or_manager()
    profile = get_authorized_pos_profile(pos_profile, company=company)
    if tab not in ("history", "returns", "partial"):
        frappe.throw(_("Invalid invoice tab."))
    use_pos = cint(profile.get("create_pos_invoice_instead_of_sales_invoice"))
    doctypes = ["POS Invoice"] if use_pos else ["Sales Invoice"]
    filters = {"company": profile.company, "docstatus": 1, "is_return": int(tab == "returns")}
    if tab == "partial":
        filters["outstanding_amount"] = [">", 0]
    else:
        if use_pos:
            doctypes.append("Sales Invoice")
        if customer:
            filters["customer"] = str(customer)
    base = filters.copy()
    if from_date and to_date:
        filters["posting_date"] = ["between", [getdate(from_date), getdate(to_date)]]
    elif from_date:
        filters["posting_date"] = [">=", getdate(from_date)]
    elif to_date:
        filters["posting_date"] = ["<=", getdate(to_date)]
    if status and status != "All":
        filters["status"] = str(status)
    needle = str(search or "").strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    match = [[field, "like", f"%{needle}%"] for field in SEARCH_FIELDS] if needle else []
    totals = dict.fromkeys(SUMS, 0)
    counts = {}
    result = {"totals": totals}
    unique_name = None
    for dt in doctypes:
        groups = _groups(dt, filters, match, tab)
        counts[dt] = sum(row.row_count for row in groups)
        if match and counts[dt] == 1:
            unique_name = groups[0].first_name
        for alias in SUMS:
            totals[alias] += sum(flt(row.get(alias)) for row in groups)
        if tab == "partial":
            result["summary"] = dict(
                count=counts[dt],
                total_paid=totals["paid"],
                total_outstanding=totals["outstanding"],
                overdue_count=_status_counts(groups)["overdue"],
            )
            result["statuses"] = _status_counts(
                groups if not match and base == filters else _groups(dt, base, [], tab)
            )

    total = sum(counts.values())
    page = max(1, min(cint(page), (total + PAGE_SIZE - 1) // PAGE_SIZE))
    return dict(
        result,
        count=total,
        page=page,
        rows=_page_rows(counts, filters, match, (page - 1) * PAGE_SIZE, unique_name if total == 1 else None),
    )
