"""Runner self-test (not a problem): crashes with an uncaught exception. The runner must report an ERROR (exit 2),
never a rejection, even though Python exits with code 1 here."""
raise RuntimeError("deliberate crash")
