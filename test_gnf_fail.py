import app
grammar_text = "S -> a A B | b C\nA -> b A c | b c\nB -> d B e | d e\nC -> c C d | c d"
steps, errors, warnings = app.convert_to_gnf(grammar_text)
if errors:
    print("ERRORS:", errors)
elif steps:
    print("SUCCESS")
else:
    print("NO OUTPUT")
