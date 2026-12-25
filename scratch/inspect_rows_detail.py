with open('static/js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find("// Present Market Land Valuation Rows")
print(text[pos:pos+3500])
