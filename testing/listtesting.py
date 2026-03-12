def generate_pairs(lst):
    pairs = []
    for i in range(len(lst)):
        odd = 2 * i + 1
        even = odd + 1
        pairs.append((odd, even, lst[i]))
    return pairs

# Test
lst = ["a", "b", "c","d"]
result = generate_pairs(lst)
print(result)  # [(1, 2, 'a'), (3, 4, 'b'), (5, 6, 'c')]
