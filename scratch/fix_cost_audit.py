# -*- coding: utf-8 -*-
with open('static/js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

s1 = text.find('let costAuditHtml = "";')
if s1 != -1:
    s2 = text.find('if (p._cost_audit) {', s1)
    s3 = text.find('`;\n\n\n\n    }', s2)
    if s3 != -1:
        end_pos = s3 + len('`;\n\n\n\n    }')
        text = text[:s1] + '// Cost valuation rows removed per user specification\n    let costAuditHtml = "";' + text[end_pos:]
        with open('static/js/app.js', 'w', encoding='utf-8') as f_out:
            f_out.write(text)
        print('Successfully removed costAuditHtml from inspectFeature!')
    else:
        print('Could not find end of p._cost_audit block')
else:
    print('costAuditHtml declaration not found')
