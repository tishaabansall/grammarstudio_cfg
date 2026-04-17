import copy

def process_gnf_core(grammar):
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
                        # Substitute Aj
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

grammar = {
    "A1": [["A2", "a"], ["b"]],
    "A2": [["A1", "c"], ["d"]]
}
res, c, lr = process_gnf_core(grammar)
print(res)
