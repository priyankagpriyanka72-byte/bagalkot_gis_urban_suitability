import re

with open('static/js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

start_idx = text.find('function renderPlotInspectorCard(data)')
end_idx = text.find('function ', start_idx + 200)
func_code = text[start_idx:end_idx]

print("=== ROWS IN renderPlotInspectorCard ===")
# Find all <tr> tags or class="col-num"
matches = re.findall(r'col-num[^>]*>([^<]+)<.*?class=[\'"]prop-name[\'"][^>]*>([^<]+)<', func_code, re.DOTALL)
for num, prop in matches:
    print(f"Row {num.strip()}: {prop.strip()}")

print("\n=== SEARCH FOR 'Owner List' OR SIMILAR IN ALL FILES ===")
import glob
for ext in ['html', 'js', 'py']:
    for filepath in glob.glob(f'**/*.{ext}', recursive=True):
        if 'venv' in filepath or '.git' in filepath:
            continue
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                for line_no, line in enumerate(content.splitlines(), 1):
                    if any(term in line.lower() for term in ['owner list', 'owner-list', 'owner_list', 'ownerlist']):
                        print(f"{filepath}:{line_no}: {line.strip()}")
        except Exception:
            pass
