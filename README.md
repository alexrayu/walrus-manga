# Walrus Manga

An open lettering font for manga and comics, in Regular and Bold.

![Sample](docs/sample.png)

## Features

- Capitals only, as usual in comic lettering. Capital and small letter keys give two versions of each letter.
- Repeated letters switch between both versions, so `NOOOO!` does not look stamped.
- The `I` with bars appears only where it stands alone, as in `I` and `I'M`.
- Latin with the accents of most European languages, Cyrillic for Russian, Ukrainian, Belarusian and Bulgarian.

Switching letters and spacing need a program that supports the OpenType features `calt` and `kern`.
There are no Japanese characters.

## Install

Download the `.ttf` files from [fonts](fonts) and open them, or add them in your drawing program.

## Build

The letters are pen paths in `sources/build.py`. A slanted nib is moved along them to make the outlines.

```sh
pip install -r sources/requirements.txt
python sources/build.py Regular fonts/WalrusManga-Regular.ttf
python sources/build.py Bold fonts/WalrusManga-Bold.ttf
python sources/proof.py fonts/WalrusManga-Regular.ttf fonts/WalrusManga-Bold.ttf docs/sample.png
```

Made with [Claude Code](https://claude.com/claude-code).

## License

[SIL Open Font License 1.1](OFL.txt). You can use the fonts in free and commercial work, change them, and
bundle them with software. They cannot be sold on their own, and changed versions keep this license.
