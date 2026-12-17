# Aru

*[Versión completa en castellano](README.md)*

A small programming language whose rules come from the grammar of Aymara, an Indigenous language of the
Andes. *Aru* means "language, word".

It is not Python with translated keywords. In Aymara, the verb must say whether the speaker witnessed what they
are telling or learned it some other way. In Aru, **every value remembers how it came to be known**, and the
language will not let you rely on one that nobody checked.

**Status: experimental.** It runs, but no Aymara word has been reviewed by speakers yet.

```aru
"How many times?" jiskt'aña.        -- ask
jakhuru jaysawi imaña.              -- store the answer in jakhu; -ru marks the destination
jakhu (jakhu < 10) uñakipaña.       -- verify it: from here on, it is yours
    jakhu kuti                      -- repeat that many times
        "jallalla" uñacht'ayaña.    -- show
jan ukhamächixa                     -- if it is not so
    "That number won't do." uñacht'ayaña.
```

If you answer 2, it shows:

```
jallalla
jallalla
```

Skip the verification and Aru stops, because the number came from someone else and nobody checked it:

```aru
"How many times?" jiskt'aña.
jaysawi kuti
    "jallalla" uñacht'ayaña.
```

If you answer 2, it stops:

```
Línea 2: Este número lo dijo alguien de afuera y nadie lo comprobó. Usa uñakipaña antes de repetir.
```

("Line 2: someone outside gave this number and nobody checked it. Use *uñakipaña* before repeating.")

## The same idea in plain Python

Aru sits on a small library, `procedencia` ("provenance"). You can use it without knowing any Aymara:

```python
from procedencia import contado

times = contado(input("How many times? ")).aplicar(int)  # contado: "told", it came from outside

for _ in range(times):  # raises ProcedenciaInsuficiente: nobody checked it
    ...

times = times.verificar(lambda n: 0 < n < 10)

for _ in range(times):  # fine
    ...
```

- Mixing values lowers trust: the result is as weak as its weakest input.
- Only an explicit check raises it. A plain `if` does not.
- `range()`, `int()` and indexing require a trusted value, because Python asks for `__index__`.

## Try it

You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/ErickFP7314/aru
cd aru
uv run aru ejemplos/contar.aru             # run a program
uv run aru revisar ejemplos/condicion.aru  # warn without running
uv run aru glosar ejemplos/contar.aru      # explain every word, with book and page
```

There is also a [VS Code extension](editor/vscode/).

## About the Aymara

The author does not speak Aymara. Every word cites the book and page it comes from, and a test fails if one has
no source. Where no published word was found, programs show a gap, such as `⟨azar⟩`. That Aymara marks the source
of information is documented (Hardman et al. 1973). Building a programming language on it is our own proposal.

If you speak Aymara and something sounds wrong, please
[tell us](https://github.com/ErickFP7314/aru/issues/new?template=palabra.yml). No programming needed.

## Related work

- Perl's [taint mode](https://perldoc.perl.org/perlsec) marks outside data and demands that it be cleaned.
- Python's [`LiteralString`](https://peps.python.org/pep-0675/) separates text written in the program from the rest.
- [A Taint Mode for Python via a Library](https://research.chalmers.se/en/publication/?id=216267).

## License

Code: Apache-2.0. Language data (`src/aru/datos/`): CC BY-SA 4.0.
