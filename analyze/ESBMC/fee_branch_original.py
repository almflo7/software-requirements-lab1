distance: int = nondet_int()
__ESBMC_assume(0 <= distance <= 5)
fee = 300 if distance <= 2 else 500
if distance <= 2:
    assert fee == 300
else:
    assert fee == 500
