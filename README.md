# Walrus Manga

An open lettering font for manga and comics, in Regular, Italic, Bold and Bold Italic.
Walrus Manga Compact is a second family: heavier and slightly leaning, with tighter letters and lines.
Walrus Comic is a third family: rounder and wider, with its spacing built into the letters.

![Sample](docs/sample.png)

![Sample of Walrus Manga Compact](docs/sample-compact.png)

![Sample of Walrus Comic](docs/sample-comic.png)

## Features

- Capitals only, as usual in comic lettering. Capital and small letter keys give two versions of each letter.
- Repeated letters switch between both versions, so `NOOOO!` does not look stamped.
- The `I` with bars appears only where it stands alone, as in `I` and `I'M`.
- Latin with the accents of most European languages, Cyrillic for Russian, Ukrainian, Belarusian,
  Bulgarian, Serbian and Macedonian.

Switching letters and spacing need a program that supports the OpenType features `calt` and `kern`.
Walrus Comic needs `kern` less: most of its spacing is in the letters, for programs that ignore it, such as Clip Studio Paint.
There are no Japanese characters.

## Install

Download the `.ttf` files from [fonts](fonts) and open them, or add them in your drawing program.

## Build

The letters are pen paths in `sources/build.py`. A pen nib, held at an angle, is moved along them to make the outlines.

```sh
pip install -r sources/requirements.txt
for style in Regular Italic Bold BoldItalic; do
  python sources/build.py $style fonts/WalrusManga-$style.ttf
  python sources/build.py $style fonts/WalrusMangaCompact-$style.ttf Compact
  python sources/build.py $style fonts/WalrusComic-$style.ttf Comic
done
python sources/proof.py fonts docs/sample.png
python sources/proof.py fonts docs/sample-compact.png Compact
python sources/proof.py fonts docs/sample-comic.png Comic
```

Made with [Claude Code](https://claude.com/claude-code).

## License

[SIL Open Font License 1.1](OFL.txt). You can use the fonts in free and commercial work, change them, and
bundle them with software. They cannot be sold on their own, and changed versions keep this license.
