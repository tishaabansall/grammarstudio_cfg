import app
grammar_text = "S -> S a | b"
steps, errors, warnings = app.convert_to_gnf(grammar_text)
if errors:
    print("ERRORS:", errors)
elif steps:
    print("SUCCESS")
    import json
    with open('debug_gnf2.json', 'w') as f:
        json.dump(steps, f, indent=2)
else:
    print("NO OUTPUT")
