import app
grammar_text = "S -> AB | a\nA -> aA | a\nB -> bB | b"
steps, errors, warnings = app.convert_to_gnf(grammar_text)
if errors:
    print("ERRORS:", errors)
elif steps:
    print("SUCCESS")
    import json
    with open('debug_gnf.json', 'w') as f:
        json.dump(steps, f, indent=2)
else:
    print("NO OUTPUT")
