"""
CFG to CNF & GNF Converter - Flask Backend
==========================================
Handles parsing, validation, and step-by-step transformation
of Context-Free Grammars into Chomsky Normal Form (CNF)
and Greibach Normal Form (GNF).
"""

from flask import Flask, request, jsonify, render_template
import copy
import re
import itertools

app = Flask(__name__)


# ─────────────────────────────────────────────
#  GRAMMAR PARSING
# ─────────────────────────────────────────────

def parse_grammar(text):
    """
    Parse raw text into a grammar dict: { 'NT': [['A','b'], ['a']], ... }
    Each production is a list of symbols (strings).
    'ε' or 'eps' represents the empty string.
    """
    grammar = {}
    errors = []
    warnings = []

    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines:
        errors.append("Input is empty. Please provide at least one production rule.")
        return None, errors, warnings

    for line in lines:
        if '->' not in line:
            errors.append(f"Missing '->' in line: '{line}'. Each rule must use '->' to separate LHS from RHS.")
            continue

        parts = line.split('->', 1)
        lhs = parts[0].strip()
        rhs_str = parts[1].strip()

        if not lhs:
            errors.append(f"Left-hand side is empty in line: '{line}'.")
            continue

        if '->' in rhs_str:
            errors.append(f"Multiple '->' found in line: '{line}'. Only one arrow is allowed per production rule.")
            continue

        if not re.match(r'^[A-Z][A-Za-z0-9_\']*$', lhs):
            errors.append(f"Invalid non-terminal '{lhs}': must start with an uppercase letter.")
            continue

        if not rhs_str:
            errors.append(f"Right-hand side is empty for '{lhs}'. Use 'ε' for epsilon.")
            continue

        # Split alternatives by '|'
        alternatives = [alt.strip() for alt in rhs_str.split('|')]

        productions = []
        for alt in alternatives:
            if not alt:
                errors.append(f"Empty alternative found in rule for '{lhs}'. Use 'ε' explicitly.")
                continue
            # Tokenize: uppercase sequences = one token, lowercase sequences = one token each char? 
            # We treat each space-separated part as a symbol. If no spaces, each char is a symbol.
            if ' ' in alt:
                symbols = alt.split()
            else:
                # Expand: uppercase letters are NTs, everything else is terminals
                symbols = []
                i = 0
                while i < len(alt):
                    if alt[i].isupper():
                        # Collect full NT name (e.g., S1, A', etc.)
                        j = i + 1
                        while j < len(alt) and (alt[j].isdigit() or alt[j] in ("'", '_')):
                            j += 1
                        symbols.append(alt[i:j])
                        i = j
                    else:
                        symbols.append(alt[i])
                        i += 1

            # Normalize epsilon
            normalized = []
            for sym in symbols:
                if sym in ('ε', 'eps', 'epsilon', 'λ'):
                    normalized.append('ε')
                else:
                    normalized.append(sym)

            # Validate: ε must be alone
            if 'ε' in normalized and len(normalized) > 1:
                errors.append(f"Epsilon (ε) cannot appear with other symbols in '{lhs} -> {alt}'.")
                continue

            productions.append(normalized)

        if lhs in grammar:
            warnings.append(f"Duplicate rule for '{lhs}' — productions are merged.")
            grammar[lhs].extend(productions)
        else:
            grammar[lhs] = productions

    if errors:
        return None, errors, warnings

    # Check for undefined non-terminals on RHS
    defined_nts = set(grammar.keys())
    for nt, prods in grammar.items():
        for prod in prods:
            for sym in prod:
                if sym != 'ε' and sym.isupper() and sym not in defined_nts:
                    errors.append(f"Undefined non-terminal '{sym}' used in rule '{nt} -> {' '.join(prod)}'.")

    if errors:
        return None, errors, warnings

    return grammar, errors, warnings


def grammar_to_display(grammar):
    """Convert grammar dict to list of display strings."""
    lines = []
    for nt in grammar:
        prods = [' '.join(p) for p in grammar[nt]]
        lines.append(f"{nt} → {' | '.join(prods)}")
    return lines


# ─────────────────────────────────────────────
#  CNF CONVERSION STEPS
# ─────────────────────────────────────────────

def add_new_start_symbol(grammar, start):
    """
    Step 1: If start symbol appears on any RHS, add S0 -> S.
    Returns (new_grammar, new_start, changed, description)
    """
    all_rhs_symbols = []
    for prods in grammar.values():
        for prod in prods:
            all_rhs_symbols.extend(prod)

    if start in all_rhs_symbols:
        new_start = start + '0'
        # Ensure S0 is unique
        while new_start in grammar:
            new_start += '0'
        new_grammar = copy.deepcopy(grammar)
        new_grammar = {new_start: [[start]]} | new_grammar
        return new_grammar, new_start, True, f"Start symbol '{start}' appears on RHS. Added new start symbol '{new_start} → {start}'."
    return grammar, start, False, f"Start symbol '{start}' does not appear on any RHS. No new start symbol needed."


def find_nullable(grammar):
    """Find all nullable non-terminals (those that can derive ε)."""
    nullable = set()
    # Direct nullable
    for nt, prods in grammar.items():
        for prod in prods:
            if prod == ['ε']:
                nullable.add(nt)

    # Indirect nullable
    changed = True
    while changed:
        changed = False
        for nt, prods in grammar.items():
            if nt in nullable:
                continue
            for prod in prods:
                if all(sym in nullable for sym in prod):
                    nullable.add(nt)
                    changed = True
                    break
    return nullable


def remove_null_productions(grammar):
    """
    Step 2: Remove ε-productions.
    Returns (new_grammar, nullable_set, steps_description)
    """
    nullable = find_nullable(grammar)
    steps = []

    if not nullable:
        return grammar, nullable, ["No nullable variables found. No ε-productions to remove."]

    steps.append(f"Nullable variables found: {{{', '.join(sorted(nullable))}}}")

    new_grammar = {}
    for nt, prods in grammar.items():
        new_prods = set()
        for prod in prods:
            if prod == ['ε']:
                continue  # Remove direct epsilon productions
            # Generate all combinations with nullable symbols removed
            nullable_positions = [i for i, sym in enumerate(prod) if sym in nullable]
            for r in range(len(nullable_positions) + 1):
                for positions_to_remove in itertools.combinations(nullable_positions, r):
                    new_prod = [sym for i, sym in enumerate(prod) if i not in positions_to_remove]
                    if new_prod:  # Don't add empty
                        new_prods.add(tuple(new_prod))
        new_grammar[nt] = [list(p) for p in new_prods] if new_prods else []

    # Remove NTs that have no productions (other than start)
    start = list(grammar.keys())[0]
    to_delete = [nt for nt, prods in new_grammar.items() if not prods and nt != start]
    for nt in to_delete:
        del new_grammar[nt]

    steps.append("Removed all ε-productions and generated nullable substitutions.")
    return new_grammar, nullable, steps


def find_unit_pairs(grammar):
    """Find all unit pairs (A, B) where A =>* B via unit productions."""
    unit_pairs = set()
    # Direct unit productions
    for nt, prods in grammar.items():
        for prod in prods:
            if len(prod) == 1 and prod[0] in grammar:
                unit_pairs.add((nt, prod[0]))

    # Transitive closure
    changed = True
    while changed:
        changed = False
        new_pairs = set()
        for (a, b) in unit_pairs:
            for (c, d) in unit_pairs:
                if b == c and (a, d) not in unit_pairs:
                    new_pairs.add((a, d))
                    changed = True
        unit_pairs |= new_pairs

    return unit_pairs


def remove_unit_productions(grammar):
    """
    Step 3: Remove unit productions A -> B.
    Returns (new_grammar, removed_pairs)
    """
    unit_pairs = find_unit_pairs(grammar)

    if not unit_pairs:
        return grammar, []

    new_grammar = {}
    for nt in grammar:
        new_prods = []
        # Keep non-unit productions
        for prod in grammar[nt]:
            if not (len(prod) == 1 and prod[0] in grammar):
                if prod not in new_prods:
                    new_prods.append(prod)

        # Add substituted productions from unit pairs
        for (a, b) in unit_pairs:
            if a == nt:
                for prod in grammar[b]:
                    if not (len(prod) == 1 and prod[0] in grammar):
                        if prod not in new_prods:
                            new_prods.append(prod)

        new_grammar[nt] = new_prods if new_prods else grammar[nt]

    return new_grammar, list(unit_pairs)


def convert_long_productions(grammar, counter_state):
    """
    Step 4: Break productions of length > 2 into binary productions.
    Uses a shared counter_state dict to track generated variable names.
    Returns (new_grammar, new_variables)
    """
    new_grammar = {}
    new_vars = {}  # Maps tuple of symbols -> new variable name

    def get_new_var(symbols_tuple):
        if symbols_tuple not in new_vars:
            idx = counter_state.get('binarize', 0)
            var_name = f"X{idx}"
            while var_name in grammar or var_name in new_vars.values():
                idx += 1
                var_name = f"X{idx}"
            counter_state['binarize'] = idx + 1
            new_vars[symbols_tuple] = var_name
        return new_vars[symbols_tuple]

    for nt, prods in grammar.items():
        new_grammar[nt] = []
        for prod in prods:
            if len(prod) <= 2:
                new_grammar[nt].append(prod)
            else:
                # Binarize: A -> B C D becomes A -> B X1, X1 -> C D
                current = prod[:]
                first_p = []
                while len(current) > 2:
                    tail = tuple(current[1:])
                    new_var = get_new_var(tail)
                    new_grammar[nt].append([current[0], new_var])
                    current = list(tail)
                    nt = nt  # same outer NT
                # Add remaining
                # Actually we need to chain properly
                # Re-do with proper chaining
                pass

    # Redo with proper chaining
    new_grammar = {}
    new_vars_created = {}

    def binarize(prod, nt_name):
        """Recursively binarize a production."""
        if len(prod) <= 2:
            return prod, {}
        tail = tuple(prod[1:])
        if tail not in new_vars_created:
            idx = counter_state.get('binarize', 0)
            var_name = f"Y{idx}"
            while var_name in grammar or any(var_name == v for v in new_vars_created.values()):
                idx += 1
                var_name = f"Y{idx}"
            counter_state['binarize'] = idx + 1
            new_vars_created[tail] = var_name
        tail_var = new_vars_created[tail]
        return [prod[0], tail_var], {}

    for nt, prods in grammar.items():
        new_grammar[nt] = []
        for prod in prods:
            if len(prod) <= 2:
                new_grammar[nt].append(prod[:])
            else:
                # Build chain
                remaining = prod[:]
                while len(remaining) > 2:
                    tail = tuple(remaining[1:])
                    if tail not in new_vars_created:
                        idx = counter_state.get('binarize', 0)
                        var_name = f"Y{idx}"
                        while var_name in grammar or any(var_name == v for v in new_vars_created.values()):
                            idx += 1
                            var_name = f"Y{idx}"
                        counter_state['binarize'] = idx + 1
                        new_vars_created[tail] = var_name
                    new_grammar[nt].append([remaining[0], new_vars_created[tail]])
                    remaining = list(tail)
                    break  # We add the tail variable's production below

    # Add productions for new tail variables
    for tail_syms, var_name in new_vars_created.items():
        remaining = list(tail_syms)
        if var_name not in new_grammar:
            new_grammar[var_name] = []
        while len(remaining) > 2:
            sub_tail = tuple(remaining[1:])
            if sub_tail not in new_vars_created:
                idx = counter_state.get('binarize', 0)
                var_name2 = f"Y{idx}"
                while var_name2 in grammar or any(var_name2 == v for v in new_vars_created.values()):
                    idx += 1
                    var_name2 = f"Y{idx}"
                counter_state['binarize'] = idx + 1
                new_vars_created[sub_tail] = var_name2
            new_grammar[var_name] = [[remaining[0], new_vars_created[sub_tail]]]
            remaining = list(sub_tail)

        if len(remaining) == 2:
            if [remaining[0], remaining[1]] not in new_grammar.get(var_name, []):
                new_grammar.setdefault(var_name, []).append([remaining[0], remaining[1]])
        elif len(remaining) == 1:
            new_grammar.setdefault(var_name, []).append([remaining[0]])

    return new_grammar, new_vars_created


def replace_terminals_in_mixed(grammar, counter_state):
    """
    Step 5: Replace terminals in productions of length >= 2.
    E.g., A -> a B becomes A -> Ta B, Ta -> a
    Returns (new_grammar, terminal_map)
    """
    terminal_map = {}  # terminal -> new variable

    def get_terminal_var(term):
        if term not in terminal_map:
            idx = counter_state.get('terminal', 0)
            var_name = f"T{idx}"
            while var_name in grammar or any(var_name == v for v in terminal_map.values()):
                idx += 1
                var_name = f"T{idx}"
            counter_state['terminal'] = idx + 1
            terminal_map[term] = var_name
        return terminal_map[term]

    new_grammar = {}
    for nt, prods in grammar.items():
        new_grammar[nt] = []
        for prod in prods:
            if len(prod) >= 2:
                new_prod = []
                for sym in prod:
                    if sym != 'ε' and not sym[0].isupper():
                        new_prod.append(get_terminal_var(sym))
                    else:
                        new_prod.append(sym)
                new_grammar[nt].append(new_prod)
            else:
                new_grammar[nt].append(prod[:])

    # Add terminal variable productions
    for term, var in terminal_map.items():
        new_grammar[var] = [[term]]

    return new_grammar, terminal_map


def convert_to_cnf(grammar_text):
    """
    Full CNF conversion pipeline.
    Returns list of step dicts with title, explanation, grammar_before, grammar_after, changes.
    """
    grammar, errors, warnings = parse_grammar(grammar_text)
    if errors:
        return None, errors, warnings

    if not grammar:
        return None, ["Empty grammar after parsing."], warnings

    start = list(grammar.keys())[0]
    steps = []
    counter = {'binarize': 0, 'terminal': 0}

    # ── Step 1: New Start Symbol ──────────────────────────
    g_before = copy.deepcopy(grammar)
    grammar, start, changed, desc = add_new_start_symbol(grammar, start)

    steps.append({
        "step": 1,
        "title": "Add New Start Symbol",
        "explanation": (
            "In CNF, the start symbol must not appear on any right-hand side. "
            "If it does, we introduce a new start symbol S0 with the production S0 → S. "
            + desc
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": changed,
        "highlight": [f"{start} → {list(grammar.keys())[1] if changed else ''}"] if changed else []
    })

    # ── Step 2: Remove Null Productions ──────────────────
    g_before = copy.deepcopy(grammar)
    grammar, nullable, null_steps = remove_null_productions(grammar)

    steps.append({
        "step": 2,
        "title": "Remove Null (ε) Productions",
        "explanation": (
            "We find all nullable variables (those that can derive the empty string ε). "
            "For each production containing a nullable variable, we add a new version of that "
            "production with the nullable variable removed. "
            + " ".join(null_steps)
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(nullable),
        "highlight": list(nullable)
    })

    # ── Step 3: Remove Unit Productions ──────────────────
    g_before = copy.deepcopy(grammar)
    grammar, removed_pairs = remove_unit_productions(grammar)

    pair_strs = [f"{a} ⇒* {b}" for (a, b) in removed_pairs]
    steps.append({
        "step": 3,
        "title": "Remove Unit Productions",
        "explanation": (
            "Unit productions are rules of the form A → B where B is a single non-terminal. "
            "We remove them by substituting the productions of B directly into A. "
            + (f"Unit pairs found: {', '.join(pair_strs)}." if pair_strs else "No unit productions found.")
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(removed_pairs),
        "highlight": pair_strs
    })

    # ── Step 4: Binarize Long Productions ────────────────
    g_before = copy.deepcopy(grammar)
    grammar, new_bin_vars = convert_long_productions(grammar, counter)

    new_var_strs = [f"{v} → {' '.join(list(k))}" for k, v in new_bin_vars.items()]
    steps.append({
        "step": 4,
        "title": "Eliminate Long Productions (Binarize)",
        "explanation": (
            "CNF requires all productions to have at most 2 symbols on the RHS. "
            "For any production A → B C D ..., we break it into binary rules by introducing new variables. "
            "E.g., A → B C D becomes A → B Y0, Y0 → C D. "
            + (f"New variables introduced: {', '.join(new_bin_vars.values())}." if new_bin_vars else "No long productions found.")
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(new_bin_vars),
        "highlight": list(new_bin_vars.values())
    })

    # ── Step 5: Replace Terminals in Mixed Productions ───
    g_before = copy.deepcopy(grammar)
    grammar, terminal_map = replace_terminals_in_mixed(grammar, counter)

    term_strs = [f"{v} → {t}" for t, v in terminal_map.items()]
    steps.append({
        "step": 5,
        "title": "Replace Terminals in Mixed Productions",
        "explanation": (
            "In CNF, a production of length 2 must consist of exactly two non-terminals. "
            "For any terminal 'a' in a mixed production (e.g., A → a B), "
            "we introduce a new variable Ta → a and replace 'a' with Ta. "
            + (f"Terminal variables: {', '.join(term_strs)}." if term_strs else "No mixed productions found.")
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(terminal_map),
        "highlight": list(terminal_map.values())
    })

    return steps, errors, warnings


# ─────────────────────────────────────────────
#  GNF CONVERSION STEPS
# ─────────────────────────────────────────────

def rename_variables(grammar, start):
    """
    Rename all non-terminals to A1, A2, A3, ...
    Returns (new_grammar, new_start, mapping)
    """
    nts = list(grammar.keys())
    # Ensure start is first
    if start in nts:
        nts.remove(start)
        nts = [start] + nts

    mapping = {}
    for i, nt in enumerate(nts):
        mapping[nt] = f"A{i+1}"

    reverse = {v: k for k, v in mapping.items()}

    new_grammar = {}
    for nt, prods in grammar.items():
        new_nt = mapping[nt]
        new_grammar[new_nt] = []
        for prod in prods:
            new_prod = []
            for sym in prod:
                if sym in mapping:
                    new_prod.append(mapping[sym])
                else:
                    new_prod.append(sym)
            new_grammar[new_nt].append(new_prod)

    new_start = mapping[start]
    return new_grammar, new_start, mapping


def process_gnf_core(grammar):
    """
    Step 4 & 5 of GNF: Interleaved Enforce Ordering and Remove Left Recursion.
    For all productions Ai → Aj α where j < i, substitute Aj's productions.
    Then remove direct left recursion for Ai.
    Returns (new_grammar, ordering_changes, lr_vars)
    """
    def nt_index(nt):
        try: return int(nt[1:])
        except: return 999

    nts = sorted(grammar.keys(), key=nt_index)
    new_grammar = copy.deepcopy(grammar)
    ordering_changes = []
    lr_vars = []

    for i, Ai in enumerate(nts):
        # 1. Substitute Aj into Ai for j < i
        for j in range(i):
            Aj = nts[j]
            changed = True
            iterations = 0
            while changed and iterations < 100:
                changed = False
                iterations += 1
                updated_prods = []
                for prod in new_grammar[Ai]:
                    if prod and prod[0] == Aj:
                        for aj_prod in new_grammar[Aj]:
                            new_prod = aj_prod + prod[1:]
                            if new_prod not in updated_prods:
                                updated_prods.append(new_prod)
                        ordering_changes.append(f"Substituted {Aj} into {Ai}")
                        changed = True
                    else:
                        if prod not in updated_prods:
                            updated_prods.append(prod)
                if changed:
                    new_grammar[Ai] = updated_prods
        
        # 2. Remove direct left recursion for Ai
        Ai_prods = new_grammar[Ai]
        recursive = [p[1:] for p in Ai_prods if p and p[0] == Ai]
        non_recursive = [p for p in Ai_prods if not (p and p[0] == Ai)]
        
        if recursive:
            prime_var = Ai + "'"
            while prime_var in new_grammar:
                prime_var += "'"
            lr_vars.append(prime_var)
            
            new_ai_prods = []
            if non_recursive:
                for beta in non_recursive:
                    new_ai_prods.append(beta + [prime_var])
            else:
                 new_ai_prods.append([prime_var])

            new_grammar[Ai] = new_ai_prods
            
            prime_prods = []
            for alpha in recursive:
                prime_prods.append(alpha + [prime_var])
            prime_prods.append(['ε'])
            new_grammar[prime_var] = prime_prods

    return new_grammar, ordering_changes, lr_vars


def ensure_gnf_starts_with_terminal(grammar, start):
    """
    Final GNF step: ensure every production starts with a terminal.
    For Ai → Aj α where Aj starts with terminal, substitute.
    """
    def nt_index(nt):
        try:
            return int(nt[1:])
        except:
            if nt.endswith("'"):
                return 500
            return 999

    nts = sorted(grammar.keys(), key=nt_index)
    new_grammar = copy.deepcopy(grammar)
    changed = True
    iterations = 0

    while changed and iterations < 30:
        changed = False
        iterations += 1
        for Ai in list(new_grammar.keys()):
            updated = []
            for prod in new_grammar[Ai]:
                if prod and prod != ['ε'] and prod[0] in new_grammar:
                    # Starts with NT: substitute
                    Aj = prod[0]
                    for aj_prod in new_grammar[Aj]:
                        new_prod = aj_prod + prod[1:]
                        if new_prod not in updated:
                            updated.append(new_prod)
                    changed = True
                else:
                    if prod not in updated:
                        updated.append(prod)
            new_grammar[Ai] = updated

    return new_grammar


def convert_to_gnf(grammar_text):
    """
    Full GNF conversion pipeline.
    Returns list of step dicts.
    """
    grammar, errors, warnings = parse_grammar(grammar_text)
    if errors:
        return None, errors, warnings

    if not grammar:
        return None, ["Empty grammar after parsing."], warnings

    start = list(grammar.keys())[0]
    steps = []
    counter = {'binarize': 0, 'terminal': 0}

    # ── Step 1: Remove ε and Unit Productions (preprocessing) ─
    g_before = copy.deepcopy(grammar)
    grammar, nullable, null_steps = remove_null_productions(grammar)
    grammar, removed_pairs = remove_unit_productions(grammar)

    steps.append({
        "step": 1,
        "title": "Preprocessing — Remove ε and Unit Productions",
        "explanation": (
            "Before converting to GNF, we must remove ε-productions and unit productions. "
            "This is a prerequisite that ensures the grammar is in a clean form. "
            + " ".join(null_steps)
            + (f" Unit pairs removed: {', '.join(f'{a}⇒*{b}' for a,b in removed_pairs)}." if removed_pairs else "")
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(nullable) or bool(removed_pairs),
        "highlight": list(nullable) + [f"{a}→{b}" for a, b in removed_pairs]
    })

    # ── Step 2: Convert to CNF (binarize + terminal replacement) ─
    g_before = copy.deepcopy(grammar)
    grammar, new_bin_vars = convert_long_productions(grammar, counter)
    grammar, terminal_map = replace_terminals_in_mixed(grammar, counter)

    steps.append({
        "step": 2,
        "title": "Convert to CNF Form",
        "explanation": (
            "GNF conversion benefits from starting with a CNF-like structure. "
            "We binarize long productions and introduce terminal variables for mixed productions. "
            + (f"Binary vars: {', '.join(new_bin_vars.values()) if new_bin_vars else 'none'}. "
               f"Terminal vars: {', '.join(terminal_map.values()) if terminal_map else 'none'}.")
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(new_bin_vars) or bool(terminal_map),
        "highlight": list(new_bin_vars.values()) + list(terminal_map.values())
    })

    # ── Step 3: Rename Variables ──────────────────────────────
    g_before = copy.deepcopy(grammar)
    grammar, start, mapping = rename_variables(grammar, start)

    mapping_strs = [f"{old} → {new}" for old, new in mapping.items()]
    steps.append({
        "step": 3,
        "title": "Rename Variables to A1, A2, A3, …",
        "explanation": (
            "GNF requires an ordered numbering of variables. "
            "We rename all non-terminals systematically: "
            + ", ".join(mapping_strs) + ". "
            "This ordering is crucial for the next step where we enforce i < j constraints."
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": True,
        "highlight": list(mapping.values())
    })

    # ── Step 4 & 5: GNF Core Processing (Ordering & Left Recursion) ─
    g_before = copy.deepcopy(grammar)
    grammar, ordering_changes, lr_vars = process_gnf_core(grammar)

    changes_desc = []
    if ordering_changes:
        changes_desc.append(f"Substitutions made: {len(ordering_changes)}.")
    if lr_vars:
        changes_desc.append(f"New variables from LR removal: {', '.join(lr_vars)}.")

    steps.append({
        "step": 4,
        "title": "GNF Core: Enforce Ordering & Remove Left Recursion",
        "explanation": (
            "GNF requires strict variable ordering (A_i → A_j α implies j > i) and absolutely no left recursion. "
            "We systematically iterate through all variables, substituting lower-indexed variables, and immediately removing direct left recursion. "
            + (" ".join(changes_desc) if changes_desc else "No left recursion or ordering violations found.")
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": bool(ordering_changes) or bool(lr_vars),
        "highlight": lr_vars
    })

    # ── Step 5: Finalize — All productions start with terminal ─
    g_before = copy.deepcopy(grammar)
    grammar = ensure_gnf_starts_with_terminal(grammar, start)

    steps.append({
        "step": 5,
        "title": "Finalize GNF — Ensure All Productions Start with a Terminal",
        "explanation": (
            "The defining property of GNF is: every production must start with a terminal symbol "
            "followed by zero or more non-terminals. We do a final substitution pass to enforce this. "
            "After this step, the grammar is in Greibach Normal Form."
        ),
        "grammar_before": grammar_to_display(g_before),
        "grammar_after": grammar_to_display(grammar),
        "changed": g_before != grammar,
        "highlight": []
    })

    return steps, errors, warnings


# ─────────────────────────────────────────────
#  FLASK ROUTES
# ─────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/convert/cnf', methods=['POST'])
def cnf_route():
    data = request.get_json()
    grammar_text = data.get('grammar', '')
    steps, errors, warnings = convert_to_cnf(grammar_text)
    if errors:
        return jsonify({'success': False, 'errors': errors, 'warnings': warnings})
    return jsonify({'success': True, 'steps': steps, 'warnings': warnings})


@app.route('/convert/gnf', methods=['POST'])
def gnf_route():
    data = request.get_json()
    grammar_text = data.get('grammar', '')
    steps, errors, warnings = convert_to_gnf(grammar_text)
    if errors:
        return jsonify({'success': False, 'errors': errors, 'warnings': warnings})
    return jsonify({'success': True, 'steps': steps, 'warnings': warnings})


@app.route('/validate', methods=['POST'])
def validate_route():
    data = request.get_json()
    grammar_text = data.get('grammar', '')
    grammar, errors, warnings = parse_grammar(grammar_text)
    return jsonify({
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings,
        'preview': grammar_to_display(grammar) if grammar else []
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
