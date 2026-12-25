# update_css.py
css_path = "static/css/style.css"

with open(css_path, "r", encoding="utf-8") as f:
    content = f.read()

target = """/* Single Structured Assessment Table */
.gis-assessment-table-wrapper {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
}"""

if target not in content and target.replace("\n", "\r\n") not in content:
    print("TARGET NOT FOUND!")
else:
    print("TARGET FOUND!")

replacement = """/* Single Structured Assessment Table */
.gis-assessment-table-wrapper {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    overflow-x: auto;
    overflow-y: visible;
    width: 100%;
    max-width: 100%;
    box-sizing: border-box;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
    margin-bottom: 12px;
}

.gis-assessment-table {
    width: 100%;
    max-width: 100%;
    table-layout: fixed;
    border-collapse: separate;
    border-spacing: 0;
    font-size: 12px;
    line-height: 1.45;
    word-break: break-word;
    overflow-wrap: anywhere;
}

.gis-assessment-table thead th {
    background: #0f172a;
    color: #f8fafc;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    padding: 10px 12px;
    border-bottom: 1px solid #334155;
    position: sticky;
    top: 0;
    z-index: 5;
    box-sizing: border-box;
}

.gis-assessment-table thead th.col-num {
    width: 36px;
    text-align: center;
    padding: 10px 4px;
}
.gis-assessment-table thead th.col-prop {
    width: 29%;
    text-align: left;
}
.gis-assessment-table thead th.col-val {
    width: calc(71% - 36px);
    text-align: left;
}

.gis-assessment-table tbody tr {
    transition: background 0.15s ease;
    height: auto;
}
.gis-assessment-table tbody tr:nth-child(even) {
    background: #f8fafc;
}
.gis-assessment-table tbody tr:hover {
    background: #f1f5f9;
}

.gis-assessment-table tbody td {
    padding: 10px 12px;
    border-bottom: 1px solid #edf2f7;
    vertical-align: top;
    color: #334155;
    box-sizing: border-box;
    height: auto;
    word-break: break-word;
    overflow-wrap: anywhere;
    white-space: normal;
}
.gis-assessment-table tbody tr:last-child td {
    border-bottom: none;
}

.gis-assessment-table td.col-num {
    text-align: center;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 11px;
    font-weight: 700;
    color: #64748b;
    user-select: none;
    border-right: 1px solid #f1f5f9;
    padding: 10px 4px;
}

.gis-assessment-table td.col-prop {
    font-weight: 600;
    color: #1e293b;
    border-right: 1px solid #f1f5f9;
    word-break: break-word;
    overflow-wrap: break-word;
    white-space: normal;
}

.prop-title-row {
    display: flex;
    align-items: flex-start;
    gap: 6px;
    margin-bottom: 2px;
    flex-wrap: wrap;
}
.prop-icon {
    font-size: 11px;
    color: #475569;
    width: 14px;
    text-align: center;
    flex-shrink: 0;
    margin-top: 2px;
}
.prop-name {
    font-size: 12px;
    font-weight: 600;
    color: #0f172a;
    line-height: 1.35;
    word-break: break-word;
    overflow-wrap: break-word;
    white-space: normal;
    flex: 1 1 0%;
    min-width: 0;
}
.prop-cat-badge {
    display: inline-block;
    font-size: 9px;
    font-weight: 600;
    color: #64748b;
    background: #e2e8f0;
    padding: 1px 5px;
    border-radius: 4px;
    margin-top: 3px;
    letter-spacing: 0.2px;
    max-width: 100%;
    overflow-wrap: anywhere;
}

/* Values and Highlights */
.gis-assessment-table td.col-val {
    font-size: 12px;
    word-break: break-word;
    overflow-wrap: anywhere;
    white-space: normal;
}

.eng-val-key {
    display: flex;
    align-items: baseline;
    gap: 6px;
    margin-bottom: 4px;
    flex-wrap: wrap;
    max-width: 100%;
}
.eng-key-value {
    font-size: 13.5px;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: -0.1px;
    line-height: 1.4;
    word-break: break-word;
    overflow-wrap: anywhere;
    white-space: normal;
    max-width: 100%;
}
.eng-key-sub {
    font-size: 11px;
    color: #64748b;
    font-weight: 500;
    word-break: break-word;
    overflow-wrap: anywhere;
}

/* Subtle highlights for Area, RL, Land Cost, and GWT without aggressive colors */
.eng-key-highlight {
    border-left: 3px solid #0284c7;
    padding-left: 8px;
}
.eng-key-highlight.cost {
    border-left-color: #059669;
}
.eng-key-highlight.area {
    border-left-color: #2563eb;
}
.eng-key-highlight.rl {
    border-left-color: #0d9488;
}
.eng-key-highlight.gwt {
    border-left-color: #0284c7;
}

.eng-val-sub-units {
    font-size: 11.5px;
    color: #334155;
    margin-top: 3px;
    margin-bottom: 4px;
    line-height: 1.4;
    word-break: break-word;
    overflow-wrap: anywhere;
}

.eng-val-desc {
    font-size: 11px;
    color: #475569;
    margin-top: 3px;
    line-height: 1.4;
    word-break: break-word;
    overflow-wrap: anywhere;
    white-space: normal;
}

.eng-val-sub {
    font-size: 10px;
    color: #64748b;
    margin-top: 4px;
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    border-top: 1px dashed #f1f5f9;
    padding-top: 4px;
    max-width: 100%;
}

.eng-source-badge {
    background: #f1f5f9;
    color: #475569;
    font-size: 9.5px;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 4px;
    border: 1px solid #e2e8f0;
    text-transform: uppercase;
    letter-spacing: 0.3px;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
}

.eng-source-text {
    word-break: break-word;
    overflow-wrap: anywhere;
}

.eng-status-badge {
    font-size: 9.5px;
    font-weight: 600;
    padding: 1px 6px;
    border-radius: 4px;
    display: inline-flex;
    align-items: center;
    gap: 4px;
}
.eng-status-badge.verified {
    background: #ecfdf5;
    color: #065f46;
    border: 1px solid #a7f3d0;
}
.eng-status-badge.pending, .eng-status-badge.unverified {
    background: #fffbeb;
    color: #92400e;
    border: 1px solid #fde68a;
}
.eng-status-badge.notice {
    background: #f8fafc;
    color: #475569;
    border: 1px solid #cbd5e1;
}

.eng-val-unavailable {
    color: #b45309;
    font-weight: 600;
    font-style: italic;
    word-break: break-word;
    overflow-wrap: anywhere;
}

.eng-infra-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 4px 12px;
    font-size: 11px;
    margin-top: 2px;
    color: #334155;
    word-break: break-word;
}
.eng-infra-grid > div {
    min-width: 0;
    word-break: break-word;
    overflow-wrap: anywhere;
}

.eng-constraints-list {
    display: flex;
    flex-direction: column;
    gap: 3px;
    font-size: 11px;
    color: #334155;
    margin-top: 2px;
}
.eng-constraints-list > div {
    word-break: break-word;
    overflow-wrap: anywhere;
}

.gis-assessment-disclaimer-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 10.5px;
    color: #475569;
    line-height: 1.45;
}
.disclaimer-title {
    font-size: 11px;
    font-weight: 700;
    color: #1e293b;
    margin-bottom: 4px;
    display: flex;
    align-items: center;
    gap: 6px;
}
.disclaimer-actions {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 8px;
    flex-wrap: wrap;
}
.btn-bhoomi-external {
    font-size: 11px;
    font-weight: 600;
    color: #047857;
    background: #ecfdf5;
    border: 1px solid #a7f3d0;
    padding: 5px 10px;
    border-radius: 6px;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}
.btn-bhoomi-external:hover {
    background: #047857;
    color: #ffffff;
}

/* Responsive Overrides for Mobile */
@media (max-width: 640px) {
    .gis-assessment-report-header {
        padding: 10px 12px;
    }
    .report-parcel-title {
        font-size: 13px;
        word-break: break-word;
    }
    .report-meta-row {
        font-size: 10px;
        gap: 4px;
    }
    .gis-assessment-table-wrapper {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        border-radius: 10px;
        margin-bottom: 8px;
        width: 100%;
        max-width: 100%;
    }
    .gis-assessment-table {
        table-layout: fixed;
        width: 100%;
        min-width: 100%;
        font-size: 11px;
    }
    .gis-assessment-table thead th {
        padding: 8px 6px;
        font-size: 10px;
    }
    .gis-assessment-table thead th.col-num {
        width: 26px;
        padding: 8px 2px;
        font-size: 9.5px;
    }
    .gis-assessment-table thead th.col-prop {
        width: 27%;
        padding: 8px 6px;
    }
    .gis-assessment-table thead th.col-val {
        width: calc(73% - 26px);
        padding: 8px 6px;
    }
    .gis-assessment-table tbody td {
        padding: 8px 6px;
        font-size: 11px;
        line-height: 1.4;
        word-break: break-word;
        overflow-wrap: anywhere;
        white-space: normal;
    }
    .gis-assessment-table td.col-num {
        padding: 8px 2px;
        font-size: 10px;
    }
    .gis-assessment-table td.col-prop {
        padding: 8px 6px;
        word-break: break-word;
        overflow-wrap: break-word;
    }
    .gis-assessment-table td.col-val {
        padding: 8px 6px;
        word-break: break-word;
        overflow-wrap: anywhere;
        white-space: normal;
    }
    .prop-name {
        font-size: 10.5px;
        line-height: 1.3;
    }
    .prop-icon {
        font-size: 10px;
        width: 12px;
    }
    .prop-cat-badge {
        font-size: 8.5px;
        padding: 1px 4px;
    }
    .eng-key-value {
        font-size: 12px;
        line-height: 1.35;
        word-break: break-word;
        overflow-wrap: anywhere;
        white-space: normal;
    }
    .eng-val-desc {
        font-size: 10.5px;
        line-height: 1.35;
        word-break: break-word;
        overflow-wrap: anywhere;
        white-space: normal;
    }
    .eng-val-sub-units {
        font-size: 10.5px;
        word-break: break-word;
        overflow-wrap: anywhere;
    }
    .eng-val-sub {
        font-size: 9.5px;
        gap: 4px;
        word-break: break-word;
        overflow-wrap: anywhere;
    }
    .eng-source-badge {
        font-size: 8.5px;
        padding: 1px 4px;
    }
    .eng-infra-grid {
        grid-template-columns: 1fr;
        gap: 4px 6px;
    }
    .gis-assessment-disclaimer-box {
        padding: 8px 10px;
        font-size: 10px;
    }
    .disclaimer-actions {
        flex-direction: column;
        align-items: stretch;
        gap: 6px;
    }
    .btn-bhoomi-external,
    .disclaimer-actions .btn-gis-action {
        width: 100%;
        justify-content: center;
        text-align: center;
    }
}
"""

# Find start of target in content
start_marker = "/* Single Structured Assessment Table */"
idx = content.find(start_marker)
if idx != -1:
    new_content = content[:idx] + replacement
    with open(css_path, "w", encoding="utf-8") as f:
        f.write(new_content)
    print("CSS UPDATED SUCCESSFULLY!")
else:
    print("START MARKER NOT FOUND!")
